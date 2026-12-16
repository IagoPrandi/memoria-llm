"""SQLite do armazenamento (PRD E1, §5.0; PRD E3, §5.3): conexão, esquema v4, operações e consultas.

O SQLite é a verdade (princípio 1) e o único lugar onde a memória mora: os `head`s são linhas da
tabela `heads` (D-E1-16). Toda conexão liga `foreign_keys`, usa `journal_mode=DELETE` e
`synchronous=FULL` (D-E1-2); toda escrita roda em `BEGIN IMMEDIATE ... COMMIT`, com `ROLLBACK` em
qualquer exceção, então cada operação é tudo ou nada.
"""

import json
import sqlite3
import unicodedata
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from llm_memory.storage.errors import StorageError
from llm_memory.storage.layout import Layout

# v2 (E3, D-E3-3): acrescenta `decisions`. v3 (E8, D-E8-2): acrescenta `triggers.description`.
# v4 (E8, D-E8-15): acrescenta `triggers.paraphrase`.
# Sem migração: um banco de outra versão é recusado e deve ser recriado.
SCHEMA_VERSION = 4

# Ponto de injeção de falha: chamado com o nome do ponto (`before_commit`); em produção é `None`.
Hook = Callable[[str], None]

# Quebras de linha de `str.splitlines()`; as duas últimas não são caracteres de controle (Zl, Zp).
LINE_BREAKS = "\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"

# Esquema v4 (§5.0 da E1, §5.3 da E3 e §5.3 da E8), uma instrução por item (mesma transação).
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
  linked_by TEXT CHECK (linked_by IN ('ingestion', 'periodic')),
  CHECK ((previous_id IS NULL AND merged_into IS NULL) = (linked_by IS NULL)),
  CHECK (isolated = 0 OR previous_id IS NULL),
  CHECK (merged_into IS NULL OR (previous_id IS NULL AND isolated = 0))
) STRICT""",
    "CREATE INDEX memories_previous ON memories(previous_id)",
    """CREATE TABLE triggers (
  event_id INTEGER NOT NULL REFERENCES events(id),
  memory_id INTEGER NOT NULL REFERENCES memory_ids(id),
  excerpts TEXT NOT NULL CHECK (json_valid(excerpts) AND json_type(excerpts) = 'array'),
  description TEXT NOT NULL CHECK (length(description) > 0),
  paraphrase INTEGER NOT NULL CHECK (paraphrase IN (0, 1)),
  PRIMARY KEY (event_id, memory_id)
) STRICT""",
    """CREATE TABLE heads (
  id INTEGER PRIMARY KEY REFERENCES memory_ids(id),
  title TEXT NOT NULL,
  previous_id INTEGER REFERENCES memories(id),
  linked_by TEXT CHECK (linked_by IN ('ingestion', 'periodic')),
  consolidated INTEGER NOT NULL CHECK (consolidated IN (0, 1)),
  CHECK ((previous_id IS NULL) = (linked_by IS NULL))
) STRICT""",
    # `title` repetido não é colisão (D-E1-17): índice comum, consultado por `ids_for_title`.
    "CREATE INDEX heads_title ON heads(title)",
    # `decisions` (E3, D-E3-2): uma linha por `memory` nova, gravada na transação do efeito;
    # `target_id` é nulo só em `new_root`.
    """CREATE TABLE decisions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  memory_id INTEGER NOT NULL UNIQUE REFERENCES memory_ids(id),
  outcome TEXT NOT NULL CHECK (outcome IN
    ('merge', 'supersede', 'branch', 'late_event', 'new_root')),
  target_id INTEGER REFERENCES memory_ids(id),
  linked_by TEXT NOT NULL CHECK (linked_by IN ('ingestion', 'periodic')),
  model TEXT NOT NULL,
  decided_at TEXT NOT NULL,
  CHECK ((outcome = 'new_root') = (target_id IS NULL))
) STRICT""",
    # Imutabilidade (§12.1, RF-20): events, memories, triggers e decisions nunca mudam; `heads`
    # aceita UPDATE e DELETE.
    *(
        f"""CREATE TRIGGER {table}_no_{verb.lower()} BEFORE {verb} ON {table}
BEGIN SELECT RAISE(ABORT, '{table} is immutable: {verb} is not allowed'); END"""
        for table in ("events", "memories", "triggers", "decisions")
        for verb in ("UPDATE", "DELETE")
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
    """Ligação de um `event` a uma `memory`, com os trechos (`excerpts`) que a motivaram e a
    síntese deles (`description`, D-E8-2); `paraphrase` marca a `description` com palavras que não
    estão nos `excerpts` nem no `title` (D-E8-15)."""

    event_id: int
    excerpts: tuple[str, ...]
    description: str
    paraphrase: bool


@dataclass(frozen=True)
class MemoryRow:
    id: int
    title: str
    previous_id: int | None
    isolated: bool
    merged_into: int | None
    linked_by: str | None


@dataclass(frozen=True)
class Decision:
    """Registro da aplicação de um resultado da `consolidation` a uma `memory` nova (§5.3)."""

    id: int
    memory_id: int
    outcome: str
    target_id: int | None
    linked_by: str
    model: str
    decided_at: str


@dataclass(frozen=True)
class HeadRow:
    """Um `head` (a `memory` na `surface`): `previous_id` e `linked_by` nascem juntos."""

    id: int
    title: str
    previous_id: int | None
    linked_by: str | None
    consolidated: bool


def normalize_title(title: str) -> str:
    """Devolve o `title` em NFC ou recusa (`StorageError`) o que não pode ser `title` de `head`.

    Recusa o vazio (ou só espaços), a quebra de linha e o caractere de controle. *M1.8:* recusa
    também o substituto isolado (categoria `Cs`), que não tem forma em UTF-8 e que o SQLite não
    grava. As mensagens não repetem o texto do `title`.
    """
    normalized = unicodedata.normalize("NFC", title)
    if not normalized.strip():
        raise StorageError("title is empty or has only whitespace")
    if any(character in LINE_BREAKS for character in normalized):
        raise StorageError("title contains a line break")
    if any(unicodedata.category(character) == "Cc" for character in normalized):
        raise StorageError("title contains a control character")
    if any(unicodedata.category(character) == "Cs" for character in normalized):
        raise StorageError("title contains a lone surrogate")
    return normalized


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

        Para gravar: cria `home` e, num banco novo, o esquema v2 (sob demanda); termina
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
            f"version {SCHEMA_VERSION} and never migrates: recreate the database"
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
            return self._insert_event(text, occurred_at, source, received_at)

    def _insert_event(
        self, text: str, occurred_at: str | None, source: str | None, received_at: str
    ) -> int:
        cursor = self.conn.execute(
            "INSERT INTO events (text, occurred_at, source, received_at) VALUES (?, ?, ?, ?)",
            (text, occurred_at, source, received_at),
        )
        return int(cursor.lastrowid)

    def _insert_head(self, title: str, triggers: Sequence[Trigger]) -> int:
        """Aloca o `id`, grava o `head` (`consolidated = 0`) e os `trigger`s; já em transação."""
        cursor = self.conn.execute("INSERT INTO memory_ids DEFAULT VALUES")
        memory_id = int(cursor.lastrowid)
        self.conn.execute(
            "INSERT INTO heads (id, title, previous_id, linked_by, consolidated) "
            "VALUES (?, ?, NULL, NULL, 0)",
            (memory_id, title),
        )
        self.conn.executemany(
            "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
            "VALUES (?, ?, ?, ?, ?)",
            [
                (
                    t.event_id,
                    memory_id,
                    json.dumps(list(t.excerpts), ensure_ascii=False),
                    t.description,
                    int(t.paraphrase),
                )
                for t in triggers
            ],
        )
        return memory_id

    def create_head(
        self, title: str, *, triggers: Sequence[Trigger], hook: Hook | None = None
    ) -> int:
        """Cria um `head`, numa única transação, e devolve o `id`.

        Recusa, antes da transação, a lista vazia de `trigger`s (D-E1-12) e o `title` inválido
        (`normalize_title`). Dentro dela: aloca o `id` em `memory_ids`, grava a linha de `heads`
        (`consolidated = 0`, sem `previous`) e os `trigger`s. Uma exceção (ou `hook`) antes do
        `COMMIT` não deixa `id`, `head` nem `trigger`. `hook("before_commit")` roda dentro.
        """
        if not triggers:
            raise StorageError(f"{self.path}: a head needs at least one trigger")
        try:
            normalized = normalize_title(title)
        except StorageError as error:
            raise StorageError(f"{self.path}: {error}") from error
        with self.transaction():
            memory_id = self._insert_head(normalized, triggers)
            if hook is not None:
                hook("before_commit")
        return memory_id

    def add_event_with_heads(
        self,
        text: str,
        occurred_at: str | None,
        source: str | None,
        received_at: str,
        memories: Sequence[tuple[str, str, Sequence[str], bool]],
        *,
        hook: Hook | None = None,
    ) -> tuple[int, list[int]]:
        """Grava um `event` e os `head`s das suas `memory` numa única transação (D-E2-1).

        `memories` é uma lista de `(title, description, excerpts, paraphrase)`. Recusa, antes da
        transação, a lista vazia, `excerpts` vazio, `excerpt` vazio ou que não é substring de
        `text`, `description` vazia e `title` inválido (`normalize_title`); as mensagens trazem
        posições (a partir de 1), nunca o texto. Dentro
        dela: o `event` e, por `memory`, o `id` em `memory_ids`, o `head` (`consolidated = 0`) e o
        `trigger`. Uma exceção (ou `hook`) antes do `COMMIT` não deixa `event`, `id`, `head` nem
        `trigger`. `hook("before_commit")` roda dentro. Devolve `(event_id, [memory_id, ...])`.
        """
        if not memories:
            raise StorageError(f"{self.path}: an event needs at least one memory")
        prepared: list[tuple[str, str, tuple[str, ...], bool]] = []
        for position, (title, description, excerpts, paraphrase) in enumerate(memories, start=1):
            try:
                normalized = normalize_title(title)
            except StorageError as error:
                raise StorageError(f"{self.path}: memory {position}: {error}") from error
            if not excerpts:
                raise StorageError(f"{self.path}: memory {position} has no excerpts")
            if any(not excerpt for excerpt in excerpts):
                raise StorageError(f"{self.path}: memory {position} has an empty excerpt")
            if any(excerpt not in text for excerpt in excerpts):
                raise StorageError(
                    f"{self.path}: memory {position} has an excerpt that is not in the event text"
                )
            if not description:
                raise StorageError(f"{self.path}: memory {position} has an empty description")
            prepared.append((normalized, description, tuple(excerpts), paraphrase))
        with self.transaction():
            event_id = self._insert_event(text, occurred_at, source, received_at)
            memory_ids = [
                self._insert_head(title, [Trigger(event_id, excerpts, description, paraphrase)])
                for title, description, excerpts, paraphrase in prepared
            ]
            if hook is not None:
                hook("before_commit")
        return event_id, memory_ids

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
            "SELECT event_id, excerpts, description, paraphrase FROM triggers WHERE memory_id = ? "
            "ORDER BY event_id",
            (memory_id,),
        )
        return [
            Trigger(event_id, tuple(json.loads(excerpts)), description, bool(paraphrase))
            for event_id, excerpts, description, paraphrase in rows
        ]

    def head_triggers(self) -> dict[int, list[Trigger]]:
        """`trigger`s de cada `head`, por `event_id`, numa só consulta (a base da busca; M9.2)."""
        triggers: dict[int, list[Trigger]] = {}
        for memory_id, event_id, excerpts, description, paraphrase in self._rows(
            "SELECT t.memory_id, t.event_id, t.excerpts, t.description, t.paraphrase "
            "FROM triggers t JOIN heads h ON h.id = t.memory_id ORDER BY t.memory_id, t.event_id"
        ):
            triggers.setdefault(memory_id, []).append(
                Trigger(event_id, tuple(json.loads(excerpts)), description, bool(paraphrase))
            )
        return triggers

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

    def get_head(self, memory_id: int) -> HeadRow | None:
        rows = self._rows(
            "SELECT id, title, previous_id, linked_by, consolidated FROM heads WHERE id = ?",
            (memory_id,),
        )
        if not rows:
            return None
        id_, title, previous_id, linked_by, consolidated = rows[0]
        return HeadRow(id_, title, previous_id, linked_by, bool(consolidated))

    def heads_list(self) -> list[tuple[int, str]]:
        """`(id, title)` de todos os `head`s, por `id` (base do `list_heads` da E4, RNF-05)."""
        return [
            (id_, title) for id_, title in self._rows("SELECT id, title FROM heads ORDER BY id")
        ]

    def heads_with_previous(self) -> list[tuple[int, str, int | None]]:
        """`(id, title, previous_id)` de todos os `head`s, por `id`, numa consulta só (M6.3)."""
        return [
            (id_, title, previous_id)
            for id_, title, previous_id in self._rows(
                "SELECT id, title, previous_id FROM heads ORDER BY id"
            )
        ]

    def head_descriptions(self) -> dict[int, list[tuple[str, bool]]]:
        """`(description, paraphrase)` dos `trigger`s de cada `head`, por `event_id`, numa só
        consulta."""
        descriptions: dict[int, list[tuple[str, bool]]] = {}
        for memory_id, description, paraphrase in self._rows(
            "SELECT t.memory_id, t.description, t.paraphrase FROM triggers t "
            "JOIN heads h ON h.id = t.memory_id "
            "ORDER BY t.memory_id, t.event_id"
        ):
            descriptions.setdefault(memory_id, []).append((description, bool(paraphrase)))
        return descriptions

    def readable_siblings(self, event_id: int) -> list[tuple[int, str]]:
        """`(id, title)` das `memory` legíveis com `trigger` do `event`, por `id` (achado 7).

        Legível: `head`, ou `memory` das `depths` com `isolated = 0` e `merged_into` nulo
        (D-E4-4). Só leitura.
        """
        rows = self._rows(
            "SELECT h.id, h.title FROM heads h JOIN triggers t ON t.memory_id = h.id "
            "WHERE t.event_id = ? "
            "UNION "
            "SELECT m.id, m.title FROM memories m JOIN triggers t ON t.memory_id = m.id "
            "WHERE t.event_id = ? AND m.isolated = 0 AND m.merged_into IS NULL "
            "ORDER BY 1",
            (event_id, event_id),
        )
        return [(id_, title) for id_, title in rows]

    def ids_for_title(self, title: str) -> list[int]:
        """`id`s dos `head`s com este `title` (em NFC; a caixa conta), por `id`."""
        normalized = unicodedata.normalize("NFC", title)
        rows = self._rows("SELECT id FROM heads WHERE title = ? ORDER BY id", (normalized,))
        return [row[0] for row in rows]

    def pending_events(self) -> list[int]:
        """`id`s dos `event`s que têm `head` `pending` (`consolidated = 0`), em ordem crescente."""
        rows = self._rows(
            "SELECT DISTINCT t.event_id FROM triggers t JOIN heads h ON h.id = t.memory_id "
            "WHERE h.consolidated = 0 ORDER BY t.event_id"
        )
        return [row[0] for row in rows]

    def pending_heads_of(self, event_id: int) -> list[int]:
        """`id`s dos `head`s `pending` com `trigger` do `event`, em ordem crescente (o lote)."""
        rows = self._rows(
            "SELECT h.id FROM heads h JOIN triggers t ON t.memory_id = h.id "
            "WHERE h.consolidated = 0 AND t.event_id = ? ORDER BY h.id",
            (event_id,),
        )
        return [row[0] for row in rows]

    def consolidated_heads(self, *, without_events: Sequence[int] = ()) -> list[tuple[int, str]]:
        """`(id, title)` dos `head`s consolidados, por `id`, sem os que têm `trigger` de algum dos
        `event`s de `without_events` (as irmãs do lote não são candidatas; RF-15)."""
        marks = ", ".join("?" for _ in without_events)
        excluded = (
            f"AND NOT EXISTS (SELECT 1 FROM triggers t WHERE t.memory_id = h.id "
            f"AND t.event_id IN ({marks})) "
            if without_events
            else ""
        )
        rows = self._rows(
            f"SELECT h.id, h.title FROM heads h WHERE h.consolidated = 1 {excluded}ORDER BY h.id",
            tuple(without_events),
        )
        return [(id_, title) for id_, title in rows]

    def get_decision(self, memory_id: int) -> Decision | None:
        """A `decision` gravada para a `memory` nova `memory_id`, ou `None` se não há."""
        rows = self._rows(
            "SELECT id, memory_id, outcome, target_id, linked_by, model, decided_at "
            "FROM decisions WHERE memory_id = ?",
            (memory_id,),
        )
        return Decision(*rows[0]) if rows else None

    def path_to_root(self, memory_id: int) -> list[int]:
        """`id`s da `memory` (`head` ou não) até a raiz, seguindo `previous_id` (começa por ela).

        `id` que não é `head` nem `memory` é `StorageError`, nunca lista vazia. Um laço na cadeia
        (que o esquema não impede e o `check` não vê) também é `StorageError`, em vez de repetir
        sem fim.
        """
        head = self.get_head(memory_id)
        if head is not None:
            previous_id = head.previous_id
        else:
            memory = self.get_memory(memory_id)
            if memory is None:
                raise StorageError(f"{self.path}: {memory_id} is neither a head nor a memory")
            previous_id = memory.previous_id
        path = [memory_id]
        while previous_id is not None:
            if previous_id in path:
                raise StorageError(f"{self.path}: the chain of {memory_id} loops at {previous_id}")
            path.append(previous_id)
            memory = self.get_memory(previous_id)
            if memory is None:
                raise StorageError(f"{self.path}: previous {previous_id} is not in memories")
            previous_id = memory.previous_id
        return path
