"""SQLite do armazenamento (PRD E1, §5.3 e §5.4): conexão, esquema v1 e operações de banco.

O SQLite é a verdade (princípio 1). Toda conexão liga `foreign_keys`, usa `journal_mode=DELETE`
e `synchronous=FULL` (D-E1-2); toda escrita roda em `BEGIN IMMEDIATE ... COMMIT`, com `ROLLBACK`
em qualquer exceção. Nada aqui toca em `.md`: os arquivos são do `heads` (M1.4) e do `surface`
(M1.5), que compõem estas operações.
"""

import json
import sqlite3
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from llm_memory.storage.errors import StorageError
from llm_memory.storage.layout import Layout

SCHEMA_VERSION = 1

# Ponto de injeção de falha (§5.8): chamado com o nome do ponto; em produção é `None`.
Hook = Callable[[str], None]

# Esquema v1 exatamente como na §5.3, uma instrução por item (executadas na mesma transação).
SCHEMA_STATEMENTS: tuple[str, ...] = (
    """CREATE TABLE events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  text TEXT NOT NULL,
  occurred_at TEXT,
  source TEXT,
  received_at TEXT NOT NULL
) STRICT""",
    "CREATE TABLE memory_ids (id INTEGER PRIMARY KEY AUTOINCREMENT) STRICT",
    """CREATE TABLE memories (
  id INTEGER PRIMARY KEY REFERENCES memory_ids(id),
  title TEXT NOT NULL,
  previous_id INTEGER REFERENCES memories(id),
  isolated INTEGER NOT NULL CHECK (isolated IN (0, 1)),
  merged_into INTEGER REFERENCES memory_ids(id),
  linked_by TEXT CHECK (linked_by IN ('ingestion', 'read', 'periodic')),
  CHECK ((previous_id IS NULL AND merged_into IS NULL) = (linked_by IS NULL)),
  CHECK (isolated = 0 OR previous_id IS NULL),
  CHECK (merged_into IS NULL OR (previous_id IS NULL AND isolated = 0))
) STRICT""",
    "CREATE INDEX memories_previous ON memories(previous_id)",
    """CREATE TABLE triggers (
  event_id INTEGER NOT NULL REFERENCES events(id),
  memory_id INTEGER NOT NULL REFERENCES memory_ids(id),
  excerpts TEXT NOT NULL CHECK (json_valid(excerpts) AND json_type(excerpts) = 'array'),
  PRIMARY KEY (event_id, memory_id)
) STRICT""",
    """CREATE TABLE pending_creates (
  memory_id INTEGER PRIMARY KEY REFERENCES memory_ids(id),
  title TEXT NOT NULL,
  collides_with INTEGER REFERENCES memory_ids(id)
) STRICT""",
    """CREATE TABLE pending_exits (
  memory_id INTEGER PRIMARY KEY REFERENCES memories(id),
  kind TEXT NOT NULL CHECK (kind IN ('superseded', 'isolated', 'merged')),
  leaving_file TEXT NOT NULL,
  successor_id INTEGER REFERENCES memory_ids(id),
  successor_file TEXT,
  linked_by TEXT CHECK (linked_by IN ('ingestion', 'read', 'periodic')),
  CHECK ((kind = 'isolated') = (successor_id IS NULL)),
  CHECK ((successor_id IS NULL) = (successor_file IS NULL))
) STRICT""",
    # Imutabilidade (§12.1, RF-20): events, memories e triggers nunca mudam.
    *(
        f"""CREATE TRIGGER {table}_no_{verb.lower()} BEFORE {verb} ON {table}
BEGIN SELECT RAISE(ABORT, '{table} is immutable: {verb} is not allowed'); END"""
        for table in ("events", "memories", "triggers")
        for verb in ("UPDATE", "DELETE")
    ),
    # Registros de intenção só aceitam INSERT e DELETE.
    *(
        f"""CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table}
BEGIN SELECT RAISE(ABORT, '{table} accepts only INSERT and DELETE: UPDATE is not allowed'); END"""
        for table in ("pending_creates", "pending_exits")
    ),
)


@dataclass(frozen=True)
class Event:
    id: int
    text: str
    occurred_at: str | None
    source: str | None
    received_at: str


@dataclass(frozen=True)
class Trigger:
    """Ligação de um `event` a uma `memory`, com os trechos (`excerpts`) que a motivaram."""

    event_id: int
    excerpts: tuple[str, ...]


@dataclass(frozen=True)
class MemoryRow:
    id: int
    title: str
    previous_id: int | None
    isolated: bool
    merged_into: int | None
    linked_by: str | None


@dataclass(frozen=True)
class PendingCreate:
    memory_id: int
    title: str
    collides_with: int | None


@dataclass(frozen=True)
class PendingExit:
    memory_id: int
    kind: str
    leaving_file: str
    successor_id: int | None
    successor_file: str | None
    linked_by: str | None


@contextmanager
def _storage_errors(path: Path) -> Iterator[None]:
    """Converte `sqlite3.Error` em `StorageError` com o caminho do banco e a regra violada."""
    try:
        yield
    except sqlite3.Error as error:
        raise StorageError(f"{path}: {error}") from error


class Database:
    """Conexão com `memory.db`. Use `Database.open`; feche com `close()` ou `with`."""

    def __init__(self, path: Path, conn: sqlite3.Connection, *, writable: bool):
        self.path = path
        self.conn = conn
        self.writable = writable

    @classmethod
    def open(cls, layout: Layout, *, write: bool) -> Self:
        """Abre o banco.

        Para gravar: cria `home` e `heads/` e, num banco novo, o esquema v1 (sob demanda); termina
        com uma transação mínima de escrita (D-E1-14, achado 23 do PRD E1). Uma queda dentro da
        transação, antes do `COMMIT`, deixa um `memory.db-journal` com cabeçalho zerado, que o
        SQLite não trata como quente e só apaga na próxima transação de escrita; essa transação,
        feita já na abertura, o apaga (o banco não muda). Quem abre para gravar nunca deixa para
        trás um diário assim.
        Para ler: nunca cria nada e não escreve; banco ausente é `StorageError`, e a conexão é
        `mode=ro`.
        """
        path = layout.db_path
        with _storage_errors(path):
            if write:
                layout.create()
                conn = sqlite3.connect(path, isolation_level=None)
            else:
                if not path.is_file():
                    raise StorageError(
                        f"{path}: database not found (nothing is created when opening to read)"
                    )
                conn = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, isolation_level=None)
        database = cls(path, conn, writable=write)
        try:
            database._configure()
            database._ensure_schema()
            if write:
                database._discard_stale_journal()
        except BaseException:
            conn.close()
            raise
        return database

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """`BEGIN IMMEDIATE ... COMMIT`; qualquer exceção desfaz tudo e sobe."""
        if not self.writable:
            raise StorageError(f"{self.path}: opened to read only, writes are not allowed")
        with _storage_errors(self.path):
            self.conn.execute("BEGIN IMMEDIATE")
            try:
                yield
                self.conn.execute("COMMIT")
            except BaseException:
                if self.conn.in_transaction:
                    self.conn.execute("ROLLBACK")
                raise

    def _configure(self) -> None:
        # `foreign_keys` vem desligado por padrão (achado 15): ligar em toda conexão.
        with _storage_errors(self.path):
            self.conn.execute("PRAGMA foreign_keys=ON")
            self.conn.execute("PRAGMA synchronous=FULL")
            mode = self.conn.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
        self._require("foreign_keys", 1)
        self._require("synchronous", 2)  # 2 = FULL
        if str(mode).lower() != "delete":
            raise StorageError(f"{self.path}: journal_mode is {mode!r}, expected 'delete'")

    def _require(self, pragma: str, expected: int) -> None:
        value = self._scalar(f"PRAGMA {pragma}")
        if value != expected:
            raise StorageError(f"{self.path}: PRAGMA {pragma} is {value!r}, expected {expected}")

    def _ensure_schema(self) -> None:
        version = self._scalar("PRAGMA user_version")
        if version == SCHEMA_VERSION:
            return
        is_new = self._scalar("SELECT COUNT(*) FROM sqlite_master") == 0
        if version == 0 and is_new and self.writable:
            with self.transaction():
                for statement in SCHEMA_STATEMENTS:
                    self.conn.execute(statement)
                self.conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            return
        raise StorageError(
            f"{self.path}: unsupported schema version {version}; this build supports only "
            f"version {SCHEMA_VERSION} and never migrates silently"
        )

    def _discard_stale_journal(self) -> None:
        """Escrita mínima (D-E1-14): o SQLite apaga o diário sem cabeçalho que a queda deixou."""
        with self.transaction():
            self.conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def _rows(self, sql: str, params: Sequence[Any] = ()) -> list[tuple[Any, ...]]:
        with _storage_errors(self.path):
            return self.conn.execute(sql, params).fetchall()

    def _scalar(self, sql: str, params: Sequence[Any] = ()) -> Any:
        return self._rows(sql, params)[0][0]

    # ------------------------------------------------------------------ escritas

    def add_event(
        self, text: str, occurred_at: str | None, source: str | None, received_at: str
    ) -> int:
        """Grava um `event` (imutável depois) e devolve o `id`."""
        with self.transaction():
            cursor = self.conn.execute(
                "INSERT INTO events (text, occurred_at, source, received_at) VALUES (?, ?, ?, ?)",
                (text, occurred_at, source, received_at),
            )
            return int(cursor.lastrowid)

    def create_memory_record(
        self,
        title: str,
        triggers: Sequence[Trigger],
        collides_with: int | None = None,
        hook: Hook | None = None,
    ) -> int:
        """Passo 1 de `create_head` (D-E1-9), numa única transação.

        Aloca o `id` em `memory_ids`, grava os `trigger`s e a linha de `pending_creates` e
        devolve o `id`. Não há alocação nem `trigger` avulsos: uma exceção (ou `hook`) antes do
        `COMMIT` não deixa `id`, `trigger` nem `pending_creates`. `hook("before_commit")` roda
        dentro da transação.
        """
        with self.transaction():
            cursor = self.conn.execute("INSERT INTO memory_ids DEFAULT VALUES")
            memory_id = int(cursor.lastrowid)
            self.conn.executemany(
                "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, ?, ?)",
                [
                    (t.event_id, memory_id, json.dumps(list(t.excerpts), ensure_ascii=False))
                    for t in triggers
                ],
            )
            self.conn.execute(
                "INSERT INTO pending_creates (memory_id, title, collides_with) VALUES (?, ?, ?)",
                (memory_id, title, collides_with),
            )
            if hook is not None:
                hook("before_commit")
        return memory_id

    def record_exit(
        self,
        memory_id: int,
        *,
        kind: str,
        title: str,
        leaving_file: str,
        previous_id: int | None = None,
        memory_linked_by: str | None = None,
        successor_id: int | None = None,
        successor_file: str | None = None,
        linked_by: str | None = None,
        hook: Hook | None = None,
    ) -> None:
        """Passo 1 da saída da `surface` (§5.8), sem a parte de arquivos, numa transação.

        Insere `memory_id` em `memories` (`isolated` e `merged_into` vêm de `kind` e do
        sucessor; `previous_id` e `memory_linked_by` são os do `.md` que sai) e a linha de
        `pending_exits`; em `merged`, copia os `trigger`s dele para o sucessor (D-E1-10).
        `hook("before_commit")` roda dentro da transação.
        """
        with self.transaction():
            self.conn.execute(
                "INSERT INTO memories (id, title, previous_id, isolated, merged_into, linked_by) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    memory_id,
                    title,
                    previous_id,
                    1 if kind == "isolated" else 0,
                    successor_id if kind == "merged" else None,
                    memory_linked_by,
                ),
            )
            self.conn.execute(
                "INSERT INTO pending_exits "
                "(memory_id, kind, leaving_file, successor_id, successor_file, linked_by) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (memory_id, kind, leaving_file, successor_id, successor_file, linked_by),
            )
            if kind == "merged":
                self.conn.execute(
                    "INSERT INTO triggers (event_id, memory_id, excerpts) "
                    "SELECT event_id, ?, excerpts FROM triggers WHERE memory_id = ?",
                    (successor_id, memory_id),
                )
            if hook is not None:
                hook("before_commit")

    def delete_pending_create(self, memory_id: int) -> None:
        self._delete_pending("pending_creates", memory_id)

    def delete_pending_exit(self, memory_id: int) -> None:
        self._delete_pending("pending_exits", memory_id)

    def _delete_pending(self, table: str, memory_id: int) -> None:
        with self.transaction():
            cursor = self.conn.execute(f"DELETE FROM {table} WHERE memory_id = ?", (memory_id,))
            if cursor.rowcount != 1:
                raise StorageError(f"{self.path}: no row in {table} for memory_id {memory_id}")

    # ------------------------------------------------------------------ consultas

    def get_event(self, event_id: int) -> Event | None:
        rows = self._rows(
            "SELECT id, text, occurred_at, source, received_at FROM events WHERE id = ?",
            (event_id,),
        )
        return Event(*rows[0]) if rows else None

    def triggers_of(self, memory_id: int) -> list[Trigger]:
        """`trigger`s de uma `memory` (`head` ou não), em ordem crescente de `event_id`."""
        rows = self._rows(
            "SELECT event_id, excerpts FROM triggers WHERE memory_id = ? ORDER BY event_id",
            (memory_id,),
        )
        return [Trigger(event_id, tuple(json.loads(excerpts))) for event_id, excerpts in rows]

    def get_memory(self, memory_id: int) -> MemoryRow | None:
        rows = self._rows(
            "SELECT id, title, previous_id, isolated, merged_into, linked_by "
            "FROM memories WHERE id = ?",
            (memory_id,),
        )
        if not rows:
            return None
        id_, title, previous_id, isolated, merged_into, linked_by = rows[0]
        return MemoryRow(id_, title, previous_id, bool(isolated), merged_into, linked_by)

    def pending_creates(self) -> list[PendingCreate]:
        rows = self._rows(
            "SELECT memory_id, title, collides_with FROM pending_creates ORDER BY memory_id"
        )
        return [PendingCreate(*row) for row in rows]

    def pending_exits(self) -> list[PendingExit]:
        rows = self._rows(
            "SELECT memory_id, kind, leaving_file, successor_id, successor_file, linked_by "
            "FROM pending_exits ORDER BY memory_id"
        )
        return [PendingExit(*row) for row in rows]
