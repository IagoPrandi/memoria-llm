"""`check` (PRD E1, §5.9 e §5.10; RF-28): confere a integridade da pasta de dados, sem alterar nada.

`check(home)` devolve a lista de `Problem(code, detail)`, cada `code` em inglês (os 17 da §5.9).
É **somente leitura**: o banco abre com `mode=ro`, nada é criado, apagado nem consertado, e o
`recovery` não roda (quem o roda é o comando que abre o armazenamento para gravar, a partir da E2).
Se existir `memory.db-journal`, o problema `hot_journal` é reportado **antes** de abrir e o banco
não é aberto (achado 16): abrir um banco com diário quente o desfaria.

O `detail` traz só `id`s, nomes de arquivo, nomes de tabela e contagens; nunca `title` nem texto de
`event` ou `excerpt` (§5.11). A ordem é determinística: pelos `code`s na ordem da §5.9 e, dentro de
cada um, pela ordem natural (nome de arquivo, `id`).

*M1.6:* onde o PRD é omisso, escolhido o mais estrito (e anotado na §5.9):
- com `hot_journal` o estado do banco é indefinido: o banco não é aberto, mas as verificações que
  só olham `heads/` (`head_malformed`, `leftover_temp_file`, `head_duplicate_id`) continuam;
- `heads/` ausente ou ilegível, um arquivo em `heads/` que não é `.md` nem `.md.tmp` (ou um `.md`
  que não é arquivo) e o `.md` malformado são `head_malformed`; um `.md` malformado só entra nas
  verificações que não dependem dele; quando o conjunto de `head`s é desconhecido (pasta ilegível
  ou `.md` ilegível/malformado), `orphan_trigger`, `lost_chain` e o destino de `broken_merge` não
  rodam, para o defeito de um arquivo não virar uma linha de problema por `trigger`;
- `user_version` desconhecido: só as verificações de `heads/` rodam, porque o esquema é incerto;
- um banco ilegível (`sqlite3.Error` ao abrir ou ler) é `sqlite_integrity`.
"""

import json
import os
import sqlite3
from collections import defaultdict
from collections.abc import Sequence
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from llm_memory.storage.db import SCHEMA_VERSION, Trigger
from llm_memory.storage.errors import StorageError
from llm_memory.storage.filenames import EXTENSION, matches_title
from llm_memory.storage.head_format import Head, parse_bytes, render_body
from llm_memory.storage.heads import TEMP_SUFFIX
from llm_memory.storage.layout import DB_NAME, Layout

JOURNAL_NAME = DB_NAME + "-journal"

# Os 17 códigos da §5.9, na ordem em que o resultado é ordenado.
CODES = (
    "hot_journal",
    "sqlite_integrity",
    "unknown_schema_version",
    "head_malformed",
    "leftover_temp_file",
    "head_duplicate_id",
    "head_in_depths",
    "broken_previous",
    "previous_cycle",
    "lost_chain",
    "broken_merge",
    "head_without_trigger",
    "head_events_mismatch",
    "orphan_trigger",
    "collides_with_missing",
    "pending_create",
    "pending_exit",
)


@dataclass(frozen=True)
class Problem:
    """Um problema de integridade: o `code` (§5.9) e o `detail` (só `id`s, nomes e contagens)."""

    code: str
    detail: str


@dataclass(frozen=True)
class _HeadFile:
    name: str
    head: Head
    body: str


@dataclass(frozen=True)
class _Memory:
    id: int
    previous_id: int | None
    isolated: bool
    merged_into: int | None


@dataclass(frozen=True)
class _Data:
    memory_ids: frozenset[int]
    memories: tuple[_Memory, ...]
    # memory_id -> {event_id: excerpts (JSON, como gravado)}, ambos em ordem crescente
    triggers: dict[int, dict[int, str]]
    pending_creates: tuple[int, ...]
    pending_exits: tuple[tuple[int, str], ...]


def check(home: Path) -> list[Problem]:
    """Lê `home` e devolve os problemas encontrados (lista vazia: nada a apontar).

    Pasta de dados ou `memory.db` ausente é `StorageError` (não há o que verificar, e nada é
    criado). Todo o resto é problema devolvido, nunca exceção.
    """
    home = Path(home).resolve()
    layout = Layout(home)
    if not home.is_dir():
        raise StorageError(f"data folder does not exist: {home}")
    if not layout.db_path.is_file():
        raise StorageError(f"not initialized: {DB_NAME} not found in {home}")

    problems: list[Problem] = []
    hot_journal = (home / JOURNAL_NAME).exists()
    if hot_journal:
        problems.append(
            Problem(
                "hot_journal",
                f"{JOURNAL_NAME} exists: a transaction was interrupted and is not rolled back; "
                "the database was not opened",
            )
        )
    files, folder_problems, heads_known = _scan_heads_folder(layout.heads_dir)
    problems += folder_problems
    problems += _duplicate_ids(files)

    data: _Data | None = None
    if not hot_journal:
        try:
            database_problems, data = _read_database(layout.db_path)
        except sqlite3.Error as error:
            database_problems = [Problem("sqlite_integrity", f"cannot read the database: {error}")]
        problems += database_problems
    if data is not None:
        problems += _cross_checks(files, heads_known, data)
    return sorted(problems, key=lambda problem: CODES.index(problem.code))


# ---------------------------------------------------------------------- pasta heads/


def _scan_heads_folder(heads_dir: Path) -> tuple[list[_HeadFile], list[Problem], bool]:
    """Lê `heads/`: os `.md` válidos (por `id` e nome), os problemas e se o conjunto é conhecido."""
    problems: list[Problem] = []
    try:
        with os.scandir(heads_dir) as entries:
            found = sorted((entry.name, entry.is_file()) for entry in entries)
    except OSError as error:
        detail = f"{heads_dir.name}/: cannot list the heads folder: {error.strerror or error}"
        return [], [Problem("head_malformed", detail)], False

    files: list[_HeadFile] = []
    known = True
    for name, is_file in found:
        if name.endswith(EXTENSION + TEMP_SUFFIX):
            problems.append(
                Problem(
                    "leftover_temp_file", f"{name}: temporary file left by an interrupted write"
                )
            )
        elif not name.endswith(EXTENSION):
            problems.append(
                Problem(
                    "head_malformed",
                    f"{name}: not a head file (heads/ holds only .md files and .md.tmp leftovers)",
                )
            )
        else:
            file, problem = _read_head(heads_dir / name, name, is_file)
            if problem is not None:
                problems.append(problem)
            if file is None:
                known = False
            else:
                files.append(file)
                if not matches_title(name, file.head.title, file.head.id):
                    problems.append(
                        Problem(
                            "head_malformed",
                            f"{name}: the file name is neither <stem>.md nor <stem> (<id>).md "
                            f"of the title of head {file.head.id}",
                        )
                    )
    return sorted(files, key=lambda file: file.head.id), problems, known


def _read_head(path: Path, name: str, is_file: bool) -> tuple[_HeadFile | None, Problem | None]:
    if not is_file:
        return None, Problem("head_malformed", f"{name}: not a regular file")
    try:
        data = path.read_bytes()
    except OSError as error:
        detail = f"{name}: cannot read the file: {error.strerror or error}"
        return None, Problem("head_malformed", detail)
    try:
        head, body = parse_bytes(data, name)
    except StorageError as error:
        return None, Problem("head_malformed", str(error))
    return _HeadFile(name, head, body), None


def _duplicate_ids(files: Sequence[_HeadFile]) -> list[Problem]:
    names: dict[int, list[str]] = defaultdict(list)
    for file in files:
        names[file.head.id].append(file.name)
    return [
        Problem(
            "head_duplicate_id", f"head id {memory_id} is in {len(group)} files: {', '.join(group)}"
        )
        for memory_id, group in names.items()
        if len(group) > 1
    ]


# ---------------------------------------------------------------------- memory.db


def _read_database(path: Path) -> tuple[list[Problem], _Data | None]:
    """Abre `memory.db` com `mode=ro`, confere o esquema e o SQLite e lê as tabelas.

    `sqlite3.Error` sobe e vira `sqlite_integrity` em `check`. Devolve `None` no lugar dos dados
    quando o esquema é desconhecido.
    """
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version != SCHEMA_VERSION:
            detail = f"user_version is {version}, expected {SCHEMA_VERSION}"
            return [Problem("unknown_schema_version", detail)], None
        problems = [
            Problem("sqlite_integrity", f"integrity_check: {message}")
            for (message,) in db.execute("PRAGMA integrity_check")
            if message != "ok"
        ]
        problems += [
            Problem(
                "sqlite_integrity",
                f"foreign_key_check: {table} rowid {rowid} points to a missing row in {parent}",
            )
            for table, rowid, parent, _ in db.execute("PRAGMA foreign_key_check")
        ]
        triggers: dict[int, dict[int, str]] = defaultdict(dict)
        for event_id, memory_id, excerpts in db.execute(
            "SELECT event_id, memory_id, excerpts FROM triggers ORDER BY memory_id, event_id"
        ):
            triggers[memory_id][event_id] = excerpts
        data = _Data(
            memory_ids=frozenset(row[0] for row in db.execute("SELECT id FROM memory_ids")),
            memories=tuple(
                _Memory(id_, previous_id, bool(isolated), merged_into)
                for id_, previous_id, isolated, merged_into in db.execute(
                    "SELECT id, previous_id, isolated, merged_into FROM memories ORDER BY id"
                )
            ),
            triggers=dict(triggers),
            pending_creates=tuple(
                row[0] for row in db.execute("SELECT memory_id FROM pending_creates ORDER BY 1")
            ),
            pending_exits=tuple(
                (memory_id, kind)
                for memory_id, kind in db.execute(
                    "SELECT memory_id, kind FROM pending_exits ORDER BY memory_id"
                )
            ),
        )
    return problems, data


# ---------------------------------------------------------------------- banco x pasta


def _cross_checks(files: Sequence[_HeadFile], heads_known: bool, data: _Data) -> list[Problem]:
    problems: list[Problem] = []
    in_memories = {memory.id for memory in data.memories}
    head_ids = {file.head.id for file in files}
    for file in files:
        problems += _head_problems(file, in_memories, data)

    pointed = {file.head.previous for file in files if file.head.previous is not None}
    pointed |= {m.previous_id for m in data.memories if m.previous_id is not None}
    for memory in data.memories:
        if memory.previous_id is not None and memory.previous_id not in in_memories:
            problems.append(
                Problem(
                    "broken_previous",
                    f"memories row {memory.id} has previous_id {memory.previous_id}, "
                    "which is not in memories",
                )
            )
        superseded = not memory.isolated and memory.merged_into is None
        if heads_known and superseded and memory.id not in pointed:
            problems.append(
                Problem(
                    "lost_chain",
                    f"memory {memory.id} was superseded but no head and no memory has it "
                    "as previous",
                )
            )
        if memory.merged_into is not None:
            problems += _merge_problems(
                memory, memory.merged_into, in_memories, head_ids, data, heads_known
            )
    problems += _cycle_problems(data.memories)

    if heads_known:
        for memory_id, events in data.triggers.items():
            if memory_id not in head_ids and memory_id not in in_memories:
                problems.append(
                    Problem(
                        "orphan_trigger",
                        f"memory {memory_id} has triggers for events {list(events)} but is "
                        "neither a head file nor in memories",
                    )
                )
    for memory_id in data.pending_creates:
        problems.append(
            Problem(
                "pending_create",
                f"memory {memory_id}: head creation interrupted; the recovery is pending",
            )
        )
    for memory_id, kind in data.pending_exits:
        problems.append(
            Problem(
                "pending_exit",
                f"memory {memory_id}: {kind} exit interrupted; the recovery is pending",
            )
        )
    return problems


def _head_problems(file: _HeadFile, in_memories: set[int], data: _Data) -> list[Problem]:
    head, name = file.head, file.name
    problems: list[Problem] = []
    if head.id in in_memories:
        problems.append(Problem("head_in_depths", f"{name}: head {head.id} is already in memories"))
    if head.previous is not None and head.previous not in in_memories:
        problems.append(
            Problem(
                "broken_previous",
                f"{name}: head {head.id} has previous {head.previous}, which is not in memories",
            )
        )
    if head.collides_with is not None and head.collides_with not in data.memory_ids:
        problems.append(
            Problem(
                "collides_with_missing",
                f"{name}: head {head.id} has collides_with {head.collides_with}, "
                "which is not an allocated memory id",
            )
        )
    stored = data.triggers.get(head.id)
    if stored is None:
        return [
            *problems,
            Problem("head_without_trigger", f"{name}: head {head.id} has no trigger"),
        ]
    event_ids = tuple(stored)
    if head.events != event_ids:
        problems.append(
            Problem(
                "head_events_mismatch",
                f"{name}: head {head.id} lists events {list(head.events)} but its triggers are "
                f"for events {list(event_ids)}",
            )
        )
    elif not _body_matches(file.body, stored):
        problems.append(
            Problem(
                "head_events_mismatch",
                f"{name}: head {head.id} has a body that differs from the body regenerated "
                "from its triggers",
            )
        )
    return problems


def _body_matches(body: str, stored: dict[int, str]) -> bool:
    """O corpo do arquivo é o regerado dos `trigger`s? Um corpo que não se regera nunca coincide."""
    try:
        triggers = [
            Trigger(event_id, tuple(json.loads(excerpts))) for event_id, excerpts in stored.items()
        ]
        return body == render_body(triggers)
    except (ValueError, TypeError, StorageError):
        return False


def _merge_problems(
    memory: _Memory,
    destination: int,
    in_memories: set[int],
    head_ids: set[int],
    data: _Data,
    heads_known: bool,
) -> list[Problem]:
    if destination not in head_ids and destination not in in_memories:
        if not heads_known:
            return []  # o destino pode ser o `head` que não se leu
        return [
            Problem(
                "broken_merge",
                f"memory {memory.id} is merged into {destination}, which is neither a head "
                "file nor in memories",
            )
        ]
    at_destination = data.triggers.get(destination, {})
    missing = [
        event_id
        for event_id, excerpts in data.triggers.get(memory.id, {}).items()
        if at_destination.get(event_id) != excerpts
    ]
    if not missing:
        return []
    return [
        Problem(
            "broken_merge",
            f"memory {memory.id} is merged into {destination}, but its triggers for events "
            f"{missing} are missing or different there",
        )
    ]


def _cycle_problems(memories: Sequence[_Memory]) -> list[Problem]:
    """Cadeias de `previous_id` que voltam a si mesmas, uma vez cada (pelo menor `id`)."""
    previous = {memory.id: memory.previous_id for memory in memories}
    done: set[int] = set()
    problems: list[Problem] = []
    for start in previous:
        walk: list[int] = []
        node = start
        while node in previous and node not in done:
            if node in walk:
                loop = sorted(walk[walk.index(node) :])
                problems.append(
                    Problem(
                        "previous_cycle",
                        f"the previous chain loops through memory ids {loop}",
                    )
                )
                break
            walk.append(node)
            node = previous[node]
        done.update(walk)
    return problems
