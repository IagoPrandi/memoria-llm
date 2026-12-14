import hashlib
import sqlite3
import time
import unicodedata
from pathlib import Path

import pytest

from llm_memory.storage import (
    SCHEMA_VERSION,
    Database,
    HeadRow,
    Layout,
    MemoryRow,
    StorageError,
    Trigger,
)
from llm_memory.storage.db import normalize_title

SENTINEL = "sentinel-text-must-not-appear-in-errors"

TABLES = {
    "events": ["id", "text", "occurred_at", "source", "received_at"],
    "memory_ids": ["id"],
    "memories": ["id", "title", "previous_id", "isolated", "merged_into", "linked_by"],
    "triggers": ["event_id", "memory_id", "excerpts", "description", "paraphrase"],
    "heads": ["id", "title", "previous_id", "linked_by", "consolidated"],
    "decisions": ["id", "memory_id", "outcome", "target_id", "linked_by", "model", "decided_at"],
}


class InjectedFailure(Exception):
    """Falha injetada pelo teste (nunca é uma exceção do SQLite)."""


def fail_at_commit(name: str) -> None:
    raise InjectedFailure(name)


@pytest.fixture
def layout(tmp_path):
    return Layout(tmp_path / "dados")


@pytest.fixture
def db(layout):
    with Database.open(layout, write=True) as database:
        yield database


def digest(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def count(db: Database, table: str) -> int:
    return db.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def counts(db: Database) -> dict[str, int]:
    return {table: count(db, table) for table in TABLES}


def new_event(db: Database, text: str = "e") -> int:
    return db.add_event(text, None, None, "2026-12-13T00:00:00Z")


def new_head(db: Database, *events: int, title: str = "t", excerpts=("x",)) -> int:
    if not events:
        events = (new_event(db),)
    return db.create_head(title, triggers=[Trigger(e, excerpts, "d", False) for e in events])


def alloc(db: Database) -> int:
    """Aloca um `id` direto em `memory_ids` (para montar linhas cruas de teste)."""
    return db.conn.execute("INSERT INTO memory_ids DEFAULT VALUES").lastrowid


def insert_memory(db: Database, **columns) -> int:
    """Insere em `memories` pelo SQL cru, alocando o `id` antes quando não é dado."""
    row = {
        "id": None,
        "title": "t",
        "previous_id": None,
        "isolated": 0,
        "merged_into": None,
        "linked_by": None,
    }
    row.update(columns)
    if row["id"] is None:
        row["id"] = alloc(db)
    db.conn.execute(
        "INSERT INTO memories (id, title, previous_id, isolated, merged_into, linked_by) "
        "VALUES (:id, :title, :previous_id, :isolated, :merged_into, :linked_by)",
        row,
    )
    return row["id"]


def insert_head(db: Database, **columns) -> int:
    """Insere em `heads` pelo SQL cru, alocando o `id` antes quando não é dado."""
    row = {"id": None, "title": "t", "previous_id": None, "linked_by": None, "consolidated": 0}
    row.update(columns)
    if row["id"] is None:
        row["id"] = alloc(db)
    db.conn.execute(
        "INSERT INTO heads (id, title, previous_id, linked_by, consolidated) "
        "VALUES (:id, :title, :previous_id, :linked_by, :consolidated)",
        row,
    )
    return row["id"]


def refuses(db: Database, sql: str, params=()):
    """O banco recusa o comando por restrição ou gatilho; devolve a mensagem."""
    with pytest.raises(sqlite3.IntegrityError) as error:
        db.conn.execute(sql, params)
    assert not db.conn.in_transaction
    return str(error.value)


def set_user_version(path, version: int) -> None:
    raw = sqlite3.connect(path)
    raw.execute(f"PRAGMA user_version = {version}")
    raw.close()


# ---------------------------------------------------------------- criação sob demanda e leitura


def test_open_for_write_creates_the_folder_and_the_database_on_demand(layout):
    assert not layout.home.exists()

    with Database.open(layout, write=True):
        pass

    assert [p.name for p in layout.home.iterdir()] == ["memory.db"]


def test_open_for_read_creates_nothing_when_home_is_missing(layout):
    with pytest.raises(StorageError, match="database not found") as error:
        Database.open(layout, write=False)

    assert str(layout.db_path) in str(error.value)
    assert not layout.home.exists()


def test_open_for_read_creates_nothing_when_only_home_exists(layout):
    layout.home.mkdir()

    with pytest.raises(StorageError, match="database not found"):
        Database.open(layout, write=False)

    assert list(layout.home.iterdir()) == []


def test_open_for_read_keeps_the_database_bytes(layout):
    with Database.open(layout, write=True):
        pass
    before = digest(layout.db_path)

    with Database.open(layout, write=False) as database:
        assert database.get_event(1) is None

    assert digest(layout.db_path) == before
    assert [p.name for p in layout.home.iterdir()] == ["memory.db"]


def test_read_connection_refuses_writes(layout):
    with Database.open(layout, write=True):
        pass

    with Database.open(layout, write=False) as database:
        with pytest.raises(StorageError, match="read only"):
            database.add_event("e", None, None, "2026-12-13T00:00:00Z")
        with pytest.raises(StorageError, match="read only"):
            database.create_head("t", triggers=[Trigger(1, ("x",), "d", False)])


def test_open_for_write_fails_with_storage_error_when_home_is_a_file(tmp_path):
    home = tmp_path / "dados"
    home.write_bytes(b"x")

    with pytest.raises(StorageError, match="cannot create the data folder"):
        Database.open(Layout(home), write=True)


def test_open_fails_with_storage_error_when_memory_db_is_a_folder(layout):
    layout.db_path.mkdir(parents=True)

    with pytest.raises(StorageError) as error:
        Database.open(layout, write=True)

    assert str(layout.db_path) in str(error.value)


def test_database_with_non_ascii_path_opens_for_read(tmp_path):
    layout = Layout(tmp_path / "memória # ç")
    with Database.open(layout, write=True) as database:
        event_id = new_event(database, "é")

    with Database.open(layout, write=False) as database:
        assert database.get_event(event_id).text == "é"


# ---------------------------------------------------------------- PRAGMAs em toda conexão


@pytest.mark.parametrize("write", [True, False], ids=["write", "read"])
def test_foreign_keys_is_on_in_every_connection(layout, write):
    with Database.open(layout, write=True):
        pass

    for _ in range(2):  # a conexão nova também liga
        with Database.open(layout, write=write) as database:
            assert database.conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_read_connection_is_read_only_at_the_sqlite_level(layout):
    with Database.open(layout, write=True):
        pass

    with Database.open(layout, write=False) as database:
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            database.conn.execute("CREATE TABLE intrusa (a)")
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            database.conn.execute("INSERT INTO memory_ids DEFAULT VALUES")


def test_foreign_keys_refuse_a_row_that_points_to_an_unallocated_id(db):
    event_id = new_event(db)

    message = refuses(
        db,
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        "VALUES (?, 999, '[]', 'd', 0)",
        (event_id,),
    )

    assert "FOREIGN KEY" in message


@pytest.mark.parametrize("write", [True, False], ids=["write", "read"])
def test_journal_mode_is_delete_and_synchronous_is_full_in_every_connection(layout, write):
    with Database.open(layout, write=True):
        pass

    with Database.open(layout, write=write) as database:
        assert database.conn.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
        assert database.conn.execute("PRAGMA synchronous").fetchone()[0] == 2  # FULL


@pytest.mark.parametrize("write", [True, False], ids=["write", "read"])
def test_connection_uses_explicit_transactions(layout, write):
    with Database.open(layout, write=True):
        pass

    with Database.open(layout, write=write) as database:
        assert database.conn.isolation_level is None
        assert not database.conn.in_transaction


@pytest.mark.parametrize(
    ("pragma", "substitute", "message"),
    [
        ("PRAGMA foreign_keys=ON", "PRAGMA foreign_keys=OFF", "PRAGMA foreign_keys is 0"),
        ("PRAGMA synchronous=FULL", "PRAGMA synchronous=NORMAL", "PRAGMA synchronous is 1"),
        ("PRAGMA journal_mode=DELETE", "SELECT 'wal'", "journal_mode is 'wal'"),
    ],
    ids=["foreign_keys", "synchronous", "journal_mode"],
)
def test_storage_error_is_raised_when_a_pragma_does_not_hold(db, pragma, substitute, message):
    # Pragma que não "pega" não pode ser ignorado: a conexão não serve (princípio 5).
    class Refusing:
        def __init__(self, conn):
            self.conn = conn

        def execute(self, sql, *args):
            return self.conn.execute(substitute if sql == pragma else sql, *args)

    refusing = Refusing(sqlite3.connect(db.path, isolation_level=None))
    database = Database(db.path, refusing, writable=True)

    with pytest.raises(StorageError, match=message):
        database._configure()
    refusing.conn.close()


# ---------------------------------------------------------------- esquema v3


def test_new_database_has_exactly_the_six_strict_tables(db):
    rows = db.conn.execute("PRAGMA table_list").fetchall()

    tables = {
        name: strict
        for _, name, kind, _, _, strict in rows
        if kind == "table" and not name.startswith("sqlite_")
    }
    assert tables == dict.fromkeys(TABLES, 1)


@pytest.mark.parametrize("table", sorted(TABLES))
def test_table_has_exactly_the_columns_of_the_spec(db, table):
    columns = [row[1] for row in db.conn.execute(f"PRAGMA table_info({table})")]

    assert columns == TABLES[table]


def test_indexes_are_memories_previous_and_heads_title_and_the_title_is_not_unique(db):
    memories = {row[1] for row in db.conn.execute("PRAGMA index_list(memories)")}
    heads = {row[1]: row[2] for row in db.conn.execute("PRAGMA index_list(heads)")}
    columns = [row[2] for row in db.conn.execute("PRAGMA index_info(heads_title)")]

    assert "memories_previous" in memories
    assert heads["heads_title"] == 0  # não único (D-E1-17)
    assert columns == ["title"]


def test_events_and_memory_ids_use_autoincrement(db):
    sql = dict(
        db.conn.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table'").fetchall()
    )

    assert "AUTOINCREMENT" in sql["events"]
    assert "AUTOINCREMENT" in sql["memory_ids"]


def test_schema_has_only_the_eight_immutability_triggers(db):
    names = {
        row[0] for row in db.conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'")
    }

    assert names == {
        "events_no_update",
        "events_no_delete",
        "memories_no_update",
        "memories_no_delete",
        "triggers_no_update",
        "triggers_no_delete",
        "decisions_no_update",
        "decisions_no_delete",
    }


def test_new_database_has_user_version_4(db):
    assert SCHEMA_VERSION == 4
    assert db.conn.execute("PRAGMA user_version").fetchone()[0] == 4


def test_reopening_keeps_the_data_and_does_not_recreate_the_schema(layout):
    with Database.open(layout, write=True) as first:
        event_id = new_event(first, "um")

    with Database.open(layout, write=True) as second:
        assert second.get_event(event_id).text == "um"
        assert new_event(second, "dois") == event_id + 1


@pytest.mark.parametrize("write", [True, False], ids=["write", "read"])
def test_unknown_newer_schema_version_is_a_storage_error(layout, write):
    with Database.open(layout, write=True):
        pass
    set_user_version(layout.db_path, 5)
    before = digest(layout.db_path)

    with pytest.raises(StorageError, match="unsupported schema version 5") as error:
        Database.open(layout, write=write)

    assert str(layout.db_path) in str(error.value)
    assert digest(layout.db_path) == before


@pytest.mark.parametrize("version", [1, 2, 3])
@pytest.mark.parametrize("write", [True, False], ids=["write", "read"])
def test_an_older_database_is_refused_with_a_message_that_says_to_recreate_it(
    layout, write, version
):
    """D-E3-3, D-E8-2 e D-E8-15: sem migração; o banco v1, v2 ou v3 não é tocado e a mensagem manda
    recriá-lo."""
    with Database.open(layout, write=True):
        pass
    set_user_version(layout.db_path, version)
    before = digest(layout.db_path)

    with pytest.raises(StorageError) as error:
        Database.open(layout, write=write)

    message = str(error.value)
    assert f"unsupported schema version {version}" in message
    assert "supports only version 4" in message
    assert "recreate the database" in message
    assert digest(layout.db_path) == before


def test_version_zero_with_existing_tables_is_a_storage_error_and_is_not_migrated(layout):
    layout.home.mkdir()
    raw = sqlite3.connect(layout.db_path)
    raw.execute("CREATE TABLE alheia (a)")
    raw.close()
    before = digest(layout.db_path)

    with pytest.raises(StorageError, match="unsupported schema version 0"):
        Database.open(layout, write=True)

    assert digest(layout.db_path) == before


def test_empty_database_file_gets_the_schema_when_opened_to_write(layout):
    layout.home.mkdir()
    layout.db_path.write_bytes(b"")

    with Database.open(layout, write=True) as database:
        assert database.conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        assert count(database, "events") == 0


def test_empty_database_file_is_not_initialized_when_opened_to_read(layout):
    layout.home.mkdir()
    layout.db_path.write_bytes(b"")

    with pytest.raises(StorageError, match="unsupported schema version 0"):
        Database.open(layout, write=False)

    assert layout.db_path.read_bytes() == b""


# ---------------------------------------------------------------- D-E1-14: diário zerado


def leave_journal_with_zeroed_header(layout) -> Path:
    """O que uma queda real (`os._exit`) dentro da transação deixa antes do `COMMIT`.

    O SQLite só grava o cabeçalho do diário ao sincronizá-lo, antes do `COMMIT`: o arquivo existe,
    com páginas depois de um cabeçalho de 512 bytes zerado, e o SQLite não o trata como quente.
    """
    journal = layout.home / "memory.db-journal"
    journal.write_bytes(bytes(512) + b"\xab" * 4100)
    return journal


def logical_state(database: Database) -> tuple:
    schema = database.conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name")
    return (
        database.conn.execute("PRAGMA user_version").fetchone()[0],
        schema.fetchall(),
        list(database.conn.iterdump()),
    )


def test_open_for_write_discards_a_journal_with_a_zeroed_header_and_keeps_the_database(layout):
    """D-E1-14 (achado 23): a transação mínima da abertura faz o SQLite apagar o diário."""
    with Database.open(layout, write=True) as first:
        new_event(first, "um")
        new_event(first, "dois")
        before = logical_state(first)
    journal = leave_journal_with_zeroed_header(layout)

    with Database.open(layout, write=True) as second:
        assert not journal.exists()
        assert logical_state(second) == before
        assert [e.text for e in (second.get_event(1), second.get_event(2))] == ["um", "dois"]
        assert new_event(second, "tres") == 3  # a abertura seguiu para o uso normal

    assert [p.name for p in layout.home.iterdir()] == ["memory.db"]


def test_open_for_read_does_not_discard_a_journal_with_a_zeroed_header(layout):
    """Leitura não escreve (`mode=ro`): o diário fica, e o `check` segue acusando-o."""
    with Database.open(layout, write=True):
        pass
    journal = leave_journal_with_zeroed_header(layout)
    content = journal.read_bytes()
    database_before = digest(layout.db_path)

    with Database.open(layout, write=False) as reader:
        assert reader.get_event(1) is None

    assert journal.read_bytes() == content
    assert digest(layout.db_path) == database_before


def test_new_database_ends_the_opening_with_the_schema_version_and_no_journal(layout):
    with Database.open(layout, write=True) as database:
        assert database.conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        assert not database.conn.in_transaction
        assert count(database, "events") == 0

    assert [p.name for p in layout.home.iterdir()] == ["memory.db"]


def test_schema_creation_sets_user_version_in_its_own_transaction(layout):
    """A versão nasce junto com o esquema, antes da transação mínima da abertura (D-E1-14).

    Uma queda entre as duas não pode deixar um banco com tabelas e `user_version` 0, que a abertura
    seguinte recusaria como esquema alheio.
    """
    layout.create()
    conn = sqlite3.connect(layout.db_path, isolation_level=None)
    database = Database(layout.db_path, conn, writable=True)
    try:
        database._configure()
        database._ensure_schema()

        assert database.conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        assert count(database, "events") == 0
    finally:
        conn.close()


def test_failed_open_does_not_leave_the_connection_open(layout):
    with Database.open(layout, write=True):
        pass
    set_user_version(layout.db_path, 5)

    with pytest.raises(StorageError):
        Database.open(layout, write=True)

    layout.db_path.unlink()  # o Windows recusa apagar se a conexão ficou aberta


# ---------------------------------------------------------------- imutabilidade (RF-20)


@pytest.fixture
def populated(db):
    """Uma linha em `events`, `memory_ids`, `triggers`, `heads` e `memories`."""
    event_id = new_event(db, "e1")
    leaving = db.create_head("saindo", triggers=[Trigger(event_id, ("x",), "d", False)])
    successor = db.create_head("novo", triggers=[Trigger(event_id, ("y",), "d", False)])
    insert_memory(db, id=leaving)  # `leaving` já em `memories` (sem passar por `exit_surface`)
    db.conn.execute("DELETE FROM heads WHERE id = ?", (leaving,))
    db.conn.execute(
        "UPDATE heads SET previous_id = ?, linked_by = 'ingestion', consolidated = 1 WHERE id = ?",
        (leaving, successor),
    )
    return db


@pytest.mark.parametrize("table", ["events", "memories", "triggers"])
@pytest.mark.parametrize(
    ("verb", "sql"),
    [
        ("UPDATE", "UPDATE {table} SET {column} = {column}"),
        ("DELETE", "DELETE FROM {table}"),
    ],
)
def test_update_and_delete_are_refused_in_immutable_tables(populated, table, verb, sql):
    column = TABLES[table][0]
    before = counts(populated)

    message = refuses(populated, sql.format(table=table, column=column))

    assert f"{table} is immutable" in message
    assert verb in message
    assert counts(populated) == before


def test_the_description_of_a_stored_trigger_cannot_be_changed(populated):
    message = refuses(populated, "UPDATE triggers SET description = 'outra'")

    assert "triggers is immutable" in message
    assert {row[0] for row in populated.conn.execute("SELECT description FROM triggers")} == {"d"}


def test_the_paraphrase_mark_of_a_stored_trigger_cannot_be_changed(populated):
    message = refuses(populated, "UPDATE triggers SET paraphrase = 1")

    assert "triggers is immutable" in message
    assert {row[0] for row in populated.conn.execute("SELECT paraphrase FROM triggers")} == {0}


def test_update_with_a_real_change_is_refused_and_the_row_is_unchanged(populated):
    refuses(populated, "UPDATE events SET text = 'outro'")

    assert populated.get_event(1).text == "e1"


def test_heads_accepts_update_and_delete(populated):
    populated.conn.execute("UPDATE heads SET title = 'outro'")
    assert [title for _, title in populated.heads_list()] == ["outro"]

    populated.conn.execute("DELETE FROM heads")
    assert count(populated, "heads") == 0


def test_immutable_tables_accept_insert(populated):
    event_id = new_event(populated, "e2")

    assert event_id == 2
    assert count(populated, "events") == 2


# ---------------------------------------------------------------- memories (§5.0)


def test_memories_accepts_the_valid_shapes(db):
    root = insert_memory(db)  # superada, sem ligação anterior
    insert_memory(db, previous_id=root, linked_by="ingestion")
    insert_memory(db, isolated=1)
    destination = alloc(db)
    insert_memory(db, merged_into=destination, linked_by="periodic")

    assert count(db, "memories") == 4


def test_memories_refuses_previous_id_without_linked_by(db):
    root = insert_memory(db)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, previous_id=root, linked_by=None)


def test_memories_refuses_linked_by_without_previous_id_or_merged_into(db):
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, linked_by="ingestion")


def test_memories_refuses_isolated_with_previous_id(db):
    root = insert_memory(db)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, previous_id=root, linked_by="ingestion", isolated=1)


def test_memories_refuses_merged_into_with_previous_id(db):
    root = insert_memory(db)
    destination = alloc(db)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, previous_id=root, merged_into=destination, linked_by="ingestion")


def test_memories_refuses_merged_into_with_isolated(db):
    destination = alloc(db)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, merged_into=destination, isolated=1, linked_by="ingestion")


def test_memories_refuses_merged_into_without_linked_by(db):
    destination = alloc(db)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, merged_into=destination, linked_by=None)


def test_memories_refuses_an_id_that_was_not_allocated(db):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_memory(db, id=999)


def test_memories_refuses_previous_id_that_is_not_in_memories(db):
    head = alloc(db)  # alocado, mas ainda `head`: não está em `memories`

    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_memory(db, previous_id=head, linked_by="ingestion")


def test_memories_refuses_merged_into_that_was_not_allocated(db):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_memory(db, merged_into=999, linked_by="ingestion")


@pytest.mark.parametrize(
    "columns",
    [
        {"isolated": 2},
        {"isolated": "sim"},
        {"linked_by": "outro", "merged_into": 1},
        {"linked_by": "read", "merged_into": 1},
    ],
    ids=["isolated-2", "isolated-text", "linked_by-invalid", "linked_by-read"],
)
def test_memories_refuses_invalid_values(db, columns):
    alloc(db)

    with pytest.raises(sqlite3.IntegrityError):
        insert_memory(db, **columns)


# ---------------------------------------------------------------- heads (§5.0)


def test_heads_accepts_the_valid_shapes(db):
    root = insert_memory(db)
    insert_head(db)
    insert_head(db, previous_id=root, linked_by="periodic", consolidated=1)
    insert_head(db, title="repetido")
    insert_head(db, title="repetido")  # `title` repetido não é colisão (D-E1-17)

    assert count(db, "heads") == 4


def test_heads_refuses_previous_id_without_linked_by(db):
    root = insert_memory(db)

    assert "CHECK" in refuses_head(db, previous_id=root, linked_by=None)


def test_heads_refuses_linked_by_without_previous_id(db):
    assert "CHECK" in refuses_head(db, linked_by="ingestion")


@pytest.mark.parametrize(
    "columns",
    [{"consolidated": 2}, {"consolidated": "sim"}, {"title": None}],
    ids=["consolidated-2", "consolidated-text", "title-null"],
)
def test_heads_refuses_invalid_values(db, columns):
    refuses_head(db, **columns)


def test_heads_refuses_linked_by_read(db):
    root = insert_memory(db)

    assert "CHECK" in refuses_head(db, previous_id=root, linked_by="read")


def test_heads_refuses_an_id_that_was_not_allocated(db):
    assert "FOREIGN KEY" in refuses_head(db, id=999)


def test_heads_refuses_previous_id_that_is_not_in_memories(db):
    other_head = insert_head(db)

    assert "FOREIGN KEY" in refuses_head(db, previous_id=other_head, linked_by="ingestion")


def test_heads_refuses_the_same_id_twice(db):
    head = insert_head(db)

    assert "UNIQUE" in refuses_head(db, id=head)


def refuses_head(db: Database, **columns) -> str:
    with pytest.raises(sqlite3.IntegrityError) as error:
        insert_head(db, **columns)
    return str(error.value)


# ---------------------------------------------------------------- triggers


@pytest.mark.parametrize("excerpts", ["[]", '["a"]', '["não", "ação"]', "[1, [2]]"])
def test_triggers_accepts_excerpts_that_are_a_json_array(db, excerpts):
    event_id = new_event(db)

    db.conn.execute(
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        "VALUES (?, ?, ?, 'd', 0)",
        (event_id, alloc(db), excerpts),
    )

    assert count(db, "triggers") == 1


@pytest.mark.parametrize(
    "excerpts",
    ['{"a": 1}', '"texto"', "1", "null", "not json", "", '["aberto"'],
    ids=["object", "string", "number", "null", "malformed", "empty", "truncated"],
)
def test_triggers_refuses_excerpts_that_are_not_a_json_array(db, excerpts):
    event_id = new_event(db)

    message = refuses(
        db,
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        "VALUES (?, ?, ?, 'd', 0)",
        (event_id, alloc(db), excerpts),
    )

    assert "CHECK" in message


@pytest.mark.parametrize("columns", ["", ", description"], ids=["absent", "present"])
def test_triggers_refuses_an_absent_or_empty_description(db, columns):
    """`NOT NULL` recusa a coluna ausente; `CHECK (length(description) > 0)`, a vazia."""
    event_id = new_event(db)
    values = ", ''" if columns else ""

    message = refuses(
        db,
        f"INSERT INTO triggers (event_id, memory_id, excerpts{columns}, paraphrase) "
        f"VALUES (?, ?, '[]'{values}, 0)",
        (event_id, alloc(db)),
    )

    assert ("CHECK" if columns else "NOT NULL") in message
    assert count(db, "triggers") == 0


@pytest.mark.parametrize("value", [0, 1])
def test_triggers_accepts_paraphrase_zero_and_one(db, value):
    event_id = new_event(db)

    db.conn.execute(
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        "VALUES (?, ?, '[]', 'd', ?)",
        (event_id, alloc(db), value),
    )

    assert count(db, "triggers") == 1


@pytest.mark.parametrize("value", [2, -1], ids=["two", "negative"])
def test_triggers_refuses_a_paraphrase_that_is_not_zero_or_one(db, value):
    event_id = new_event(db)

    message = refuses(
        db,
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        f"VALUES (?, ?, '[]', 'd', {value})",
        (event_id, alloc(db)),
    )

    assert "CHECK" in message
    assert count(db, "triggers") == 0


def test_triggers_refuses_an_absent_or_null_paraphrase(db):
    event_id = new_event(db)

    absent = refuses(
        db,
        "INSERT INTO triggers (event_id, memory_id, excerpts, description) "
        "VALUES (?, ?, '[]', 'd')",
        (event_id, alloc(db)),
    )
    null = refuses(
        db,
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        "VALUES (?, ?, '[]', 'd', NULL)",
        (event_id, alloc(db)),
    )

    assert "NOT NULL" in absent and "paraphrase" in absent
    assert "NOT NULL" in null and "paraphrase" in null
    assert count(db, "triggers") == 0


def test_triggers_refuses_unknown_event_and_unallocated_memory(db):
    event_id = new_event(db)
    memory_id = alloc(db)

    assert "FOREIGN KEY" in refuses(
        db,
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        "VALUES (999, ?, '[]', 'd', 0)",
        (memory_id,),
    )
    assert "FOREIGN KEY" in refuses(
        db,
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        "VALUES (?, 999, '[]', 'd', 0)",
        (event_id,),
    )


def test_triggers_refuses_the_same_event_and_memory_twice(db):
    event_id = new_event(db)
    memory_id = alloc(db)
    sql = (
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        "VALUES (?, ?, '[]', 'd', 0)"
    )
    db.conn.execute(sql, (event_id, memory_id))

    assert "UNIQUE" in refuses(db, sql, (event_id, memory_id))


# ---------------------------------------------------------------- ids (RF-18, D-E1-3)


def test_memory_id_is_never_reused_after_a_simulated_crash(layout):
    first = Database.open(layout, write=True)
    event_id = new_event(first)
    confirmed = first.create_head("t", triggers=[Trigger(event_id, ("x",), "d", False)])
    first.conn.close()  # "queda": transação confirmada, conexão fechada sem mais nada

    with Database.open(layout, write=True) as second:
        after_crash = second.create_head("t", triggers=[Trigger(event_id, ("y",), "d", False)])

    assert after_crash > confirmed


def test_memory_id_is_not_reused_even_if_the_last_allocation_row_disappears(layout):
    # Apagar um `id` confirmado não é possível pela API (nem os `trigger`s aceitam DELETE); a
    # sequência do AUTOINCREMENT é que impede o reaproveitamento: simula-se com uma linha avulsa.
    first = Database.open(layout, write=True)
    last = alloc(first)
    first.conn.execute("DELETE FROM memory_ids WHERE id = ?", (last,))
    first.conn.close()

    with Database.open(layout, write=True) as second:
        event_id = new_event(second)
        allocated = second.create_head("t", triggers=[Trigger(event_id, ("x",), "d", False)])

    assert allocated > last


def test_memory_ids_grow_with_each_creation(db):
    event_id = new_event(db)

    ids = [db.create_head("t", triggers=[Trigger(event_id, ("x",), "d", False)]) for _ in range(3)]

    assert ids == sorted(set(ids))


def test_event_ids_grow_with_each_event(db):
    assert [new_event(db), new_event(db), new_event(db)] == [1, 2, 3]


# ---------------------------------------------------------------- add_event


def test_add_event_stores_all_fields_and_returns_the_id(db):
    event_id = db.add_event("não é ASCII: ação", "2026-12-01T10:00:00Z", "origem-a", "2026-12-13Z")

    event = db.get_event(event_id)
    assert (event.id, event.text) == (event_id, "não é ASCII: ação")
    assert (event.occurred_at, event.source, event.received_at) == (
        "2026-12-01T10:00:00Z",
        "origem-a",
        "2026-12-13Z",
    )


def test_add_event_accepts_missing_occurred_at_and_source(db):
    event = db.get_event(db.add_event("e", None, None, "2026-12-13Z"))

    assert (event.occurred_at, event.source) == (None, None)


def test_add_event_without_received_at_is_a_storage_error_without_the_text(db):
    with pytest.raises(StorageError) as error:
        db.add_event(SENTINEL, None, None, None)

    assert "received_at" in str(error.value)
    assert str(db.path) in str(error.value)
    assert SENTINEL not in str(error.value)
    assert count(db, "events") == 0
    assert not db.conn.in_transaction


def test_get_event_of_unknown_id_is_none(db):
    assert db.get_event(1) is None


# ---------------------------------------------------------------- normalize_title


def test_normalize_title_returns_nfc():
    decomposed = "Acao: ac" + "̧" + "ão"  # c + cedilha, a + til em pontos separados

    result = normalize_title(decomposed)

    assert result == unicodedata.normalize("NFC", decomposed)
    assert result != decomposed


@pytest.mark.parametrize(
    ("title", "message"),
    [
        ("", "empty"),
        ("   \t ", "empty"),
        ("duas\nlinhas", "line break"),
        ("com\rretorno", "line break"),
        ("separador de linha", "line break"),
        ("com\x00nulo", "control character"),
        ("com\x1btab", "control character"),
        ("com\x7fdel", "control character"),
        ("substituto\ud800isolado", "lone surrogate"),
    ],
)
def test_normalize_title_refuses_invalid_titles_without_repeating_them(title, message):
    with pytest.raises(StorageError, match=message) as error:
        normalize_title(title)

    assert title.strip() == "" or title not in str(error.value)


# ---------------------------------------------------------------- create_head


def test_create_head_allocates_id_head_and_triggers_together(db):
    first, second = new_event(db), new_event(db)

    memory_id = db.create_head(
        "título sintético",
        triggers=[Trigger(first, ("a", "b"), "d", False), Trigger(second, ("c",), "d", False)],
    )

    assert db.conn.execute("SELECT id FROM memory_ids").fetchall() == [(memory_id,)]
    assert db.get_head(memory_id) == HeadRow(memory_id, "título sintético", None, None, False)
    assert db.triggers_of(memory_id) == [
        Trigger(first, ("a", "b"), "d", False),
        Trigger(second, ("c",), "d", False),
    ]
    assert db.get_memory(memory_id) is None  # ainda é um `head`: nada em `memories`
    assert not db.conn.in_transaction


def test_create_head_stores_the_title_in_nfc_and_excerpts_as_utf8_json(db):
    event_id = new_event(db)

    memory_id = db.create_head("ão", triggers=[Trigger(event_id, ("não", "ação"), "d", False)])

    assert db.get_head(memory_id).title == "ão"
    assert db.conn.execute("SELECT excerpts FROM triggers").fetchone()[0] == '["não", "ação"]'


def test_create_head_accepts_a_repeated_title(db):
    first = new_head(db, title="igual")
    second = new_head(db, title="igual")

    assert first != second
    assert db.ids_for_title("igual") == [first, second]


def test_create_head_refuses_an_empty_trigger_list_before_the_transaction(db):
    before = counts(db)

    with pytest.raises(StorageError, match="at least one trigger") as error:
        db.create_head("t", triggers=[])

    assert str(db.path) in str(error.value)
    assert counts(db) == before  # nem o `id` foi alocado
    assert not db.conn.in_transaction


@pytest.mark.parametrize("title", ["", "  ", "a\nb", "a\x00b"])
def test_create_head_refuses_an_invalid_title_before_the_transaction(db, title):
    event_id = new_event(db)
    before = counts(db)

    with pytest.raises(StorageError) as error:
        db.create_head(title, triggers=[Trigger(event_id, ("x",), "d", False)])

    assert str(db.path) in str(error.value)
    assert counts(db) == before


def test_create_head_undone_by_an_exception_leaves_nothing(db):
    event_id = new_event(db)
    before = counts(db)

    with pytest.raises(InjectedFailure):
        db.create_head("t", triggers=[Trigger(event_id, ("x",), "d", False)], hook=fail_at_commit)

    assert counts(db) == before
    assert not db.conn.in_transaction


def test_create_head_with_an_invalid_second_trigger_leaves_nothing(db):
    event_id = new_event(db)
    before = counts(db)

    with pytest.raises(StorageError):
        db.create_head(
            "t", triggers=[Trigger(event_id, ("x",), "d", False), Trigger(999, ("y",), "d", False)]
        )

    assert counts(db) == before


def test_create_head_refuses_the_same_event_twice_and_leaves_nothing(db):
    event_id = new_event(db)
    before = counts(db)

    with pytest.raises(StorageError, match="UNIQUE"):
        db.create_head(
            "t",
            triggers=[Trigger(event_id, ("x",), "d", False), Trigger(event_id, ("y",), "d", False)],
        )

    assert counts(db) == before


def test_create_head_after_a_failure_works_and_reuses_nothing_confirmed(db):
    event_id = new_event(db)
    with pytest.raises(InjectedFailure):
        db.create_head("t", triggers=[Trigger(event_id, ("x",), "d", False)], hook=fail_at_commit)

    memory_id = db.create_head("t", triggers=[Trigger(event_id, ("x",), "d", False)])

    assert db.get_head(memory_id) is not None


# ---------------------------------------------------------------- add_event_with_heads (D-E2-1)

JOINT_TEXT = "Ana decidiu se mudar para Santos.\nBia continua em Recife."
RECEIVED_AT = "2026-12-13T00:00:00Z"


def joint(db: Database, memories, *, text: str = JOINT_TEXT, hook=None):
    return db.add_event_with_heads(text, "2026-12-01", "chat", RECEIVED_AT, memories, hook=hook)


def test_add_event_with_heads_creates_the_event_the_pending_heads_and_the_triggers(db):
    event_id, memory_ids = joint(
        db,
        [
            ("Ana moved to Santos.", "d", ["decidiu se mudar", "Santos"], False),
            ("Bia lives in Recife.", "d", ["Bia continua em Recife"], False),
        ],
    )

    assert event_id == 1
    assert len(memory_ids) == 2
    assert db.get_event(event_id).text == JOINT_TEXT
    assert db.get_event(event_id).occurred_at == "2026-12-01"
    assert db.get_event(event_id).source == "chat"
    assert db.get_event(event_id).received_at == RECEIVED_AT
    assert db.conn.execute("SELECT id FROM memory_ids ORDER BY id").fetchall() == [
        (memory_id,) for memory_id in memory_ids
    ]
    assert db.get_head(memory_ids[0]) == HeadRow(
        memory_ids[0], "Ana moved to Santos.", None, None, False
    )
    assert db.get_head(memory_ids[1]) == HeadRow(
        memory_ids[1], "Bia lives in Recife.", None, None, False
    )
    assert db.triggers_of(memory_ids[0]) == [
        Trigger(event_id, ("decidiu se mudar", "Santos"), "d", False)
    ]
    assert db.triggers_of(memory_ids[1]) == [
        Trigger(event_id, ("Bia continua em Recife",), "d", False)
    ]
    assert count(db, "memories") == 0
    assert not db.conn.in_transaction


def test_add_event_with_heads_stores_the_paraphrase_mark_of_each_memory(db):
    event_id, memory_ids = joint(
        db,
        [
            ("Ana moved to Santos.", "d", ["decidiu se mudar"], True),
            ("Bia lives in Recife.", "d", ["Bia continua em Recife"], False),
        ],
    )

    assert db.triggers_of(memory_ids[0]) == [Trigger(event_id, ("decidiu se mudar",), "d", True)]
    assert db.triggers_of(memory_ids[1]) == [
        Trigger(event_id, ("Bia continua em Recife",), "d", False)
    ]
    assert db.conn.execute("SELECT paraphrase FROM triggers ORDER BY memory_id").fetchall() == [
        (1,),
        (0,),
    ]


def test_add_event_with_heads_accepts_a_repeated_title_as_two_heads(db):
    _, memory_ids = joint(db, [("Igual.", "d", ["Ana"], False), ("Igual.", "d", ["Bia"], False)])

    assert db.ids_for_title("Igual.") == memory_ids


def test_add_event_with_heads_stores_the_title_in_nfc(db):
    _, memory_ids = joint(db, [("Cafe\u0301.", "d", ["Ana"], False)])

    assert db.get_head(memory_ids[0]).title == "Caf\u00e9."


def test_add_event_with_heads_leaves_the_schema_version_alone(db):
    joint(db, [("T.", "d", ["Ana"], False)])

    assert db.conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 4


def test_add_event_with_heads_undone_by_an_exception_in_before_commit_leaves_nothing(db):
    before = counts(db)
    sequences_before = db.conn.execute("SELECT name, seq FROM sqlite_sequence").fetchall()
    calls = []

    def hook(name: str) -> None:
        calls.append(name)
        # tudo já está escrito dentro da transação quando o `hook` roda
        assert count(db, "events") == 1
        assert count(db, "heads") == 2
        assert count(db, "triggers") == 2
        fail_at_commit(name)

    with pytest.raises(InjectedFailure):
        joint(db, [("A.", "d", ["Ana"], False), ("B.", "d", ["Bia"], False)], hook=hook)

    assert calls == ["before_commit"]
    assert counts(db) == before  # nem `event`, nem `id`, nem `head`, nem `trigger`
    assert db.conn.execute("SELECT name, seq FROM sqlite_sequence").fetchall() == sequences_before
    assert not db.conn.in_transaction


def test_add_event_with_heads_after_a_failure_reuses_the_first_ids(db):
    with pytest.raises(InjectedFailure):
        joint(db, [("A.", "d", ["Ana"], False)], hook=fail_at_commit)

    event_id, memory_ids = joint(db, [("A.", "d", ["Ana"], False)])

    assert (event_id, memory_ids) == (1, [1])


def test_add_event_with_heads_calls_the_hook_once_inside_the_transaction(db):
    inside = []

    joint(
        db,
        [("A.", "d", ["Ana"], False)],
        hook=lambda name: inside.append((name, db.conn.in_transaction)),
    )

    assert inside == [("before_commit", True)]


@pytest.mark.parametrize(
    ("memories", "message"),
    [
        ([], "at least one memory"),
        ([("A.", "d", [], False)], "memory 1 has no excerpts"),
        ([("A.", "d", ["Ana"], False), ("B.", "d", [], False)], "memory 2 has no excerpts"),
        ([("A.", "d", ["Ana", ""], False)], "memory 1 has an empty excerpt"),
        (
            [("A.", "d", ["não está no texto"], False)],
            "memory 1 has an excerpt that is not in the event text",
        ),
        (
            [("A.", "d", ["Ana"], False), ("B.", "d", ["Bia", "paráfrase"], False)],
            "memory 2 has an excerpt that is not",
        ),
        (
            [("A.", "d", ["Ana"], False), ("B.", "", ["Ana"], False)],
            "memory 2 has an empty description",
        ),
        ([("", "d", ["Ana"], False)], "memory 1: title is empty"),
        (
            [("A.", "d", ["Ana"], False), ("a\nb", "d", ["Ana"], False)],
            "memory 2: title contains a line break",
        ),
        ([("a\x00b", "d", ["Ana"], False)], "memory 1: title contains a control character"),
        ([("A\ud800", "d", ["Ana"], False)], "memory 1: title contains a lone surrogate"),
    ],
)
def test_add_event_with_heads_refuses_before_the_transaction_and_writes_nothing(
    db, memories, message
):
    before = counts(db)
    sequences_before = db.conn.execute("SELECT name, seq FROM sqlite_sequence").fetchall()

    with pytest.raises(StorageError, match=message) as error:
        joint(db, memories, hook=lambda name: pytest.fail("the hook must not run"))

    assert str(db.path) in str(error.value)
    assert counts(db) == before
    assert db.conn.execute("SELECT name, seq FROM sqlite_sequence").fetchall() == sequences_before
    assert not db.conn.in_transaction


def test_add_event_with_heads_compares_excerpts_exactly_with_no_normalization(db):
    nfc_text = "Caf\u00e9 com leite"
    nfd_excerpt = unicodedata.normalize("NFD", "Café")

    with pytest.raises(StorageError, match="not in the event text"):
        joint(db, [("A.", "d", [nfd_excerpt], False)], text=nfc_text)

    _, memory_ids = joint(db, [("A.", "d", ["Café"], False)], text=nfc_text)
    assert db.triggers_of(memory_ids[0])[0].excerpts == ("Café",)


def test_add_event_with_heads_messages_do_not_repeat_event_or_title_text(db):
    for memories in (
        [(SENTINEL, "d", ["não está no texto"], False)],
        [(SENTINEL + "\n", "d", ["Ana"], False)],
        [(SENTINEL, "d", [""], False)],
    ):
        with pytest.raises(StorageError) as error:
            joint(db, memories, text=SENTINEL + " event")

        assert SENTINEL not in str(error.value)


def test_add_event_with_heads_on_a_read_only_database_is_refused(layout):
    with Database.open(layout, write=True) as writable:
        joint(writable, [("A.", "d", ["Ana"], False)])

    with (
        Database.open(layout, write=False) as read_only,
        pytest.raises(StorageError, match="read only"),
    ):
        joint(read_only, [("B.", "d", ["Ana"], False)])


# ---------------------------------------------------------------- consultas


def test_get_head_of_an_unknown_id_is_none(db):
    assert db.get_head(1) is None


def test_get_head_returns_the_link_and_the_consolidated_flag(db):
    previous = insert_memory(db)
    head = insert_head(db, previous_id=previous, linked_by="periodic", consolidated=1)

    assert db.get_head(head) == HeadRow(head, "t", previous, "periodic", True)


def test_heads_list_returns_id_and_title_by_id(db):
    ids = [new_head(db, title=f"título {n}") for n in range(3)]

    assert db.heads_list() == [(ids[0], "título 0"), (ids[1], "título 1"), (ids[2], "título 2")]


def test_heads_with_previous_returns_id_title_and_previous_by_id_in_one_query(db):
    older = insert_memory(db)
    plain = insert_head(db, title="sem anterior")
    linked = insert_head(db, title="com anterior", previous_id=older, linked_by="ingestion")

    assert db.heads_with_previous() == [
        (plain, "sem anterior", None),
        (linked, "com anterior", older),
    ]


def test_head_descriptions_are_by_head_in_event_order_and_leave_out_non_heads(db):
    low, high = new_event(db), new_event(db)
    first = db.create_head(
        "a", triggers=[Trigger(high, ("b",), "late", True), Trigger(low, ("a",), "early", False)]
    )
    second = db.create_head("b", triggers=[Trigger(low, ("a",), "other", False)])
    insert_memory(db)

    assert db.head_descriptions() == {
        first: [("early", False), ("late", True)],
        second: [("other", False)],
    }


def test_ids_for_title_is_nfc_case_sensitive_and_empty_when_unknown(db):
    lower = new_head(db, title="café")
    upper = new_head(db, title="Café")

    assert db.ids_for_title("café") == [lower]  # NFC
    assert db.ids_for_title("Café") == [upper]  # a caixa conta
    assert db.ids_for_title("outro") == []


def test_triggers_of_is_ordered_by_event_and_empty_for_an_unknown_id(db):
    low, high = new_event(db), new_event(db)
    memory_id = db.create_head(
        "t", triggers=[Trigger(high, ("b",), "d", False), Trigger(low, ("a",), "d", False)]
    )

    assert [t.event_id for t in db.triggers_of(memory_id)] == [low, high]
    assert db.triggers_of(999) == []


def test_get_memory_returns_the_row_and_is_none_for_an_unknown_id(db):
    assert db.get_memory(1) is None
    root = insert_memory(db)
    isolated = insert_memory(db, isolated=1)

    assert db.get_memory(root) == MemoryRow(root, "t", None, False, None, None)
    assert db.get_memory(isolated).isolated is True


def test_heads_list_with_5000_heads_takes_less_than_a_second(db):
    """RNF-05: a base do `list_heads` da E4 não depende do número de arquivos (não há)."""
    with db.transaction():
        for _ in range(5000):
            db.conn.execute("INSERT INTO memory_ids DEFAULT VALUES")
        db.conn.execute(
            "INSERT INTO heads (id, title, previous_id, linked_by, consolidated) "
            "SELECT id, 'título ' || id, NULL, NULL, 0 FROM memory_ids"
        )

    started = time.perf_counter()
    heads = db.heads_list()
    elapsed = time.perf_counter() - started

    assert len(heads) == 5000
    assert heads[0] == (1, "título 1")
    assert elapsed < 1.0


def test_a_failing_query_is_a_storage_error_with_the_path(db):
    db.conn.execute("DROP TRIGGER events_no_update")  # nenhuma consulta depende disso
    db.conn.execute("ALTER TABLE events RENAME TO eventos_renomeada")

    with pytest.raises(StorageError, match="no such table") as error:
        db.get_event(1)

    assert str(db.path) in str(error.value)


# ---------------------------------------------------------------- transações


def test_transaction_takes_the_write_lock_at_once_with_begin_immediate(db):
    # `BEGIN` comum só trava na primeira escrita; `BEGIN IMMEDIATE` trava já na abertura.
    with db.transaction():
        other = sqlite3.connect(db.path, timeout=0, isolation_level=None)
        try:
            with pytest.raises(sqlite3.OperationalError, match="locked"):
                other.execute("BEGIN IMMEDIATE")
        finally:
            other.close()


def test_transaction_commits_so_that_another_connection_sees_the_data(db):
    event_id = new_event(db, "visivel")

    other = sqlite3.connect(db.path, isolation_level=None)
    try:
        assert other.execute("SELECT text FROM events WHERE id = ?", (event_id,)).fetchone() == (
            "visivel",
        )
    finally:
        other.close()


def test_transaction_rolls_back_and_reraises_any_exception(db):
    with pytest.raises(InjectedFailure), db.transaction():
        db.conn.execute("INSERT INTO memory_ids DEFAULT VALUES")
        raise InjectedFailure("meio")

    assert count(db, "memory_ids") == 0
    assert not db.conn.in_transaction


def test_transaction_converts_sqlite_errors_into_storage_error(db):
    with pytest.raises(StorageError, match="no such table"), db.transaction():
        db.conn.execute("INSERT INTO nao_existe VALUES (1)")

    assert not db.conn.in_transaction
