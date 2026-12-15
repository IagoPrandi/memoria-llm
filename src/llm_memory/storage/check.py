"""`check` (PRD E1, §5.0; RF-28): confere a integridade da pasta de dados, sem alterar nada.

`check(home)` devolve a lista de `Problem(code, detail)`, cada `code` em inglês (os 8 da §5.0). É
**somente leitura**: o banco abre com `mode=ro` e nada é criado, apagado nem consertado. Se existir
`memory.db-journal`, o problema `hot_journal` é reportado **antes** de abrir e o banco não é aberto:
abrir um banco com diário quente o desfaria. Com `hot_journal` o estado do banco é indefinido, então
só ele é reportado. Um banco ilegível (`sqlite3.Error` ao abrir ou ler) é `sqlite_integrity`, e um
`user_version` desconhecido para as verificações ali, porque o esquema é incerto.

O `detail` traz só `id`s, nomes de arquivo, nomes de tabela e contagens; nunca `title` nem texto de
`event` ou `excerpt` (§5.11). A ordem é determinística: pelos `code`s na ordem de `CODES` e, dentro
de cada um, pelo `id`.
"""

import sqlite3
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from llm_memory.storage.db import SCHEMA_VERSION
from llm_memory.storage.errors import StorageError
from llm_memory.storage.layout import DB_NAME, Layout

JOURNAL_NAME = DB_NAME + "-journal"

# Os 9 códigos (§5.0 da E1 e §5.7 da E2), na ordem em que o resultado é ordenado.
CODES = (
    "hot_journal",
    "sqlite_integrity",
    "unknown_schema_version",
    "head_in_depths",
    "lost_chain",
    "broken_merge",
    "head_without_trigger",
    "orphan_trigger",
    "event_without_trigger",
)


@dataclass(frozen=True)
class Problem:
    """Um problema de integridade: o `code` (§5.0) e o `detail` (só `id`s, nomes e contagens)."""

    code: str
    detail: str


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

    if (home / JOURNAL_NAME).exists():
        return [
            Problem(
                "hot_journal",
                f"{JOURNAL_NAME} exists: a transaction was interrupted and is not rolled back; "
                "the database was not opened",
            )
        ]
    try:
        problems = _check_database(layout.db_path)
    except sqlite3.Error as error:
        problems = [Problem("sqlite_integrity", f"cannot read the database: {error}")]
    return sorted(problems, key=lambda problem: CODES.index(problem.code))


def _check_database(path: Path) -> list[Problem]:
    """Abre `memory.db` com `mode=ro`, confere o esquema e o SQLite e cruza as tabelas.

    `sqlite3.Error` sobe e vira `sqlite_integrity` em `check`.
    """
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version != SCHEMA_VERSION:
            detail = f"user_version is {version}, expected {SCHEMA_VERSION}"
            return [Problem("unknown_schema_version", detail)]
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
        return problems + _cross_checks(db)


def _cross_checks(db: sqlite3.Connection) -> list[Problem]:
    problems = [
        Problem("head_in_depths", f"head {memory_id} is also in memories")
        for (memory_id,) in db.execute(
            "SELECT id FROM heads WHERE id IN (SELECT id FROM memories) ORDER BY id"
        )
    ]
    # Superada: nem isolada nem fundida. Precisa de um sucessor (`head` ou `memory`) que a aponte.
    problems += [
        Problem(
            "lost_chain",
            f"memory {memory_id} was superseded but no head and no memory has it as previous",
        )
        for (memory_id,) in db.execute(
            "SELECT id FROM memories WHERE isolated = 0 AND merged_into IS NULL "
            "AND id NOT IN (SELECT previous_id FROM heads WHERE previous_id IS NOT NULL) "
            "AND id NOT IN (SELECT previous_id FROM memories WHERE previous_id IS NOT NULL) "
            "ORDER BY id"
        )
    ]
    problems += _broken_merges(db)
    problems += [
        Problem("head_without_trigger", f"head {memory_id} has no trigger")
        for (memory_id,) in db.execute(
            "SELECT id FROM heads WHERE id NOT IN (SELECT memory_id FROM triggers) ORDER BY id"
        )
    ]
    orphans: dict[int, list[int]] = defaultdict(list)
    for memory_id, event_id in db.execute(
        "SELECT memory_id, event_id FROM triggers "
        "WHERE memory_id NOT IN (SELECT id FROM heads) "
        "AND memory_id NOT IN (SELECT id FROM memories) ORDER BY memory_id, event_id"
    ):
        orphans[memory_id].append(event_id)
    problems += [
        Problem(
            "orphan_trigger",
            f"memory {memory_id} has triggers for events {events} but is neither a head nor "
            "in memories",
        )
        for memory_id, events in orphans.items()
    ]
    problems += [
        Problem("event_without_trigger", f"event {event_id} has no trigger")
        for (event_id,) in db.execute(
            "SELECT id FROM events WHERE id NOT IN (SELECT event_id FROM triggers) ORDER BY id"
        )
    ]
    return problems


def _broken_merges(db: sqlite3.Connection) -> list[Problem]:
    """`merged_into` que não é `head` nem `memory`; e `trigger` que não foi para o destino."""
    problems: list[Problem] = []
    lost: set[int] = set()
    for memory_id, destination in db.execute(
        "SELECT id, merged_into FROM memories WHERE merged_into IS NOT NULL "
        "AND merged_into NOT IN (SELECT id FROM heads) "
        "AND merged_into NOT IN (SELECT id FROM memories) ORDER BY id"
    ):
        lost.add(memory_id)
        problems.append(
            Problem(
                "broken_merge",
                f"memory {memory_id} is merged into {destination}, which is neither a head nor "
                "in memories",
            )
        )
    missing: dict[tuple[int, int], list[int]] = defaultdict(list)
    for memory_id, destination, event_id in db.execute(
        "SELECT m.id, m.merged_into, t.event_id FROM memories m "
        "JOIN triggers t ON t.memory_id = m.id WHERE m.merged_into IS NOT NULL "
        "AND NOT EXISTS (SELECT 1 FROM triggers d WHERE d.memory_id = m.merged_into "
        "AND d.event_id = t.event_id AND d.excerpts = t.excerpts "
        "AND d.description = t.description AND d.paraphrase = t.paraphrase) "
        "ORDER BY m.id, t.event_id"
    ):
        if memory_id not in lost:
            missing[(memory_id, destination)].append(event_id)
    problems += [
        Problem(
            "broken_merge",
            f"memory {memory_id} is merged into {destination}, but its triggers for events "
            f"{events} are missing or different there",
        )
        for (memory_id, destination), events in missing.items()
    ]
    return problems
