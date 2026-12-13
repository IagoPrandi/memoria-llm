import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from llm_memory.storage import (
    SCHEMA_VERSION,
    Database,
    Layout,
    MemoryRow,
    PendingExit,
    StorageError,
    Trigger,
)

SENTINEL = "sentinel-text-must-not-appear-in-errors"

TABLES = {
    "events": ["id", "text", "occurred_at", "source", "received_at"],
    "memory_ids": ["id"],
    "memories": ["id", "title", "previous_id", "isolated", "merged_into", "linked_by"],
    "triggers": ["event_id", "memory_id", "excerpts"],
    "pending_creates": ["memory_id", "title", "collides_with"],
    "pending_exits": [
        "memory_id",
        "kind",
        "leaving_file",
        "successor_id",
        "successor_file",
        "linked_by",
    ],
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
    """`head` sintético: aloca o `id` e grava os `trigger`s e a linha de `pending_creates`."""
    if not events:
        events = (new_event(db),)
    return db.create_memory_record(title, [Trigger(e, excerpts) for e in events])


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


def insert_pending_exit(db: Database, **columns) -> None:
    row = {
        "memory_id": None,
        "kind": "superseded",
        "leaving_file": "a.md",
        "successor_id": None,
        "successor_file": None,
        "linked_by": None,
    }
    row.update(columns)
    db.conn.execute(
        "INSERT INTO pending_exits "
        "(memory_id, kind, leaving_file, successor_id, successor_file, linked_by) "
        "VALUES (:memory_id, :kind, :leaving_file, :successor_id, :successor_file, :linked_by)",
        row,
    )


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


def test_open_for_write_creates_folder_heads_and_database_on_demand(layout):
    assert not layout.home.exists()

    with Database.open(layout, write=True):
        pass

    assert layout.home.is_dir()
    assert layout.heads_dir.is_dir()
    assert layout.db_path.is_file()
    assert sorted(p.name for p in layout.home.iterdir()) == ["heads", "memory.db"]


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


def test_open_for_read_keeps_database_bytes_and_creates_no_heads_folder(layout):
    with Database.open(layout, write=True):
        pass
    layout.heads_dir.rmdir()
    before = digest(layout.db_path)

    with Database.open(layout, write=False) as database:
        assert database.get_event(1) is None

    assert digest(layout.db_path) == before
    assert sorted(p.name for p in layout.home.iterdir()) == ["memory.db"]


def test_read_connection_refuses_writes(layout):
    with Database.open(layout, write=True):
        pass

    with Database.open(layout, write=False) as database:
        with pytest.raises(StorageError, match="read only"):
            database.add_event("e", None, None, "2026-12-13T00:00:00Z")
        with pytest.raises(StorageError, match="read only"):
            database.create_memory_record("t", [])


def test_open_for_write_fails_with_storage_error_when_home_is_a_file(tmp_path):
    home = tmp_path / "dados"
    home.write_bytes(b"x")

    with pytest.raises(StorageError, match="cannot create the data folders"):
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
        "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, 999, '[]')",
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


# ---------------------------------------------------------------- esquema v1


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


def test_memories_previous_index_exists_on_previous_id(db):
    indexes = {row[1] for row in db.conn.execute("PRAGMA index_list(memories)")}
    columns = [row[2] for row in db.conn.execute("PRAGMA index_info(memories_previous)")]

    assert "memories_previous" in indexes
    assert columns == ["previous_id"]


def test_events_and_memory_ids_use_autoincrement(db):
    sql = dict(
        db.conn.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table'").fetchall()
    )

    assert "AUTOINCREMENT" in sql["events"]
    assert "AUTOINCREMENT" in sql["memory_ids"]


def test_schema_has_the_eight_immutability_triggers(db):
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
        "pending_creates_no_update",
        "pending_exits_no_update",
    }


def test_new_database_has_user_version_1(db):
    assert SCHEMA_VERSION == 1
    assert db.conn.execute("PRAGMA user_version").fetchone()[0] == 1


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
    set_user_version(layout.db_path, 2)
    before = digest(layout.db_path)

    with pytest.raises(StorageError, match="unsupported schema version 2") as error:
        Database.open(layout, write=write)

    assert str(layout.db_path) in str(error.value)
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
        assert database.conn.execute("PRAGMA user_version").fetchone()[0] == 1
        assert count(database, "events") == 0


def test_empty_database_file_is_not_initialized_when_opened_to_read(layout):
    layout.home.mkdir()
    layout.db_path.write_bytes(b"")

    with pytest.raises(StorageError, match="unsupported schema version 0"):
        Database.open(layout, write=False)

    assert layout.db_path.read_bytes() == b""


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

    assert sorted(p.name for p in layout.home.iterdir()) == ["heads", "memory.db"]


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


def test_new_database_ends_the_opening_with_user_version_1_and_no_journal(layout):
    with Database.open(layout, write=True) as database:
        assert database.conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        assert not database.conn.in_transaction
        assert count(database, "events") == 0

    assert sorted(p.name for p in layout.home.iterdir()) == ["heads", "memory.db"]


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
    set_user_version(layout.db_path, 3)

    with pytest.raises(StorageError):
        Database.open(layout, write=True)

    layout.db_path.unlink()  # o Windows recusa apagar se a conexão ficou aberta


# ---------------------------------------------------------------- imutabilidade (RF-20)


@pytest.fixture
def populated(db):
    """Uma linha em cada tabela: `event`, `id`, `trigger`, `pending_creates`, `memories` e saída."""
    event_id = new_event(db, "e1")
    leaving = db.create_memory_record("t-saindo", [Trigger(event_id, ("x",))])
    successor = db.create_memory_record("t-novo", [Trigger(event_id, ("y",))], None)
    db.record_exit(
        leaving,
        kind="superseded",
        title="t-saindo",
        leaving_file="t-saindo.md",
        successor_id=successor,
        successor_file="t-novo.md",
        linked_by="ingestion",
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


def test_update_with_a_real_change_is_refused_and_the_row_is_unchanged(populated):
    refuses(populated, "UPDATE events SET text = 'outro'")

    assert populated.get_event(1).text == "e1"


@pytest.mark.parametrize("table", ["pending_creates", "pending_exits"])
def test_update_is_refused_in_the_intent_tables(populated, table):
    column = TABLES[table][0]

    message = refuses(populated, f"UPDATE {table} SET {column} = {column}")

    assert f"{table} accepts only INSERT and DELETE" in message


def test_intent_tables_accept_insert_and_delete(populated):
    assert count(populated, "pending_creates") == 2
    assert count(populated, "pending_exits") == 1

    populated.conn.execute("DELETE FROM pending_creates")
    populated.conn.execute("DELETE FROM pending_exits")

    assert count(populated, "pending_creates") == 0
    assert count(populated, "pending_exits") == 0


def test_immutable_tables_accept_insert(populated):
    event_id = new_event(populated, "e2")

    assert event_id == 2
    assert count(populated, "events") == 2


# ---------------------------------------------------------------- memories (§5.3)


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
        insert_memory(db, linked_by="read")


def test_memories_refuses_isolated_with_previous_id(db):
    root = insert_memory(db)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, previous_id=root, linked_by="read", isolated=1)


def test_memories_refuses_merged_into_with_previous_id(db):
    root = insert_memory(db)
    destination = alloc(db)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, previous_id=root, merged_into=destination, linked_by="read")


def test_memories_refuses_merged_into_with_isolated(db):
    destination = alloc(db)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, merged_into=destination, isolated=1, linked_by="read")


def test_memories_refuses_merged_into_without_linked_by(db):
    destination = alloc(db)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_memory(db, merged_into=destination, linked_by=None)


def test_memories_refuses_an_id_that_was_not_allocated(db):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_memory(db, id=999)


def test_memories_refuses_previous_id_that_is_not_in_memories(db):
    head = alloc(db)  # alocado, mas ainda `head`: não está em `memories` (D5)

    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_memory(db, previous_id=head, linked_by="read")


def test_memories_refuses_merged_into_that_was_not_allocated(db):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_memory(db, merged_into=999, linked_by="read")


@pytest.mark.parametrize(
    "columns",
    [{"isolated": 2}, {"isolated": "sim"}, {"linked_by": "outro", "merged_into": 1}],
    ids=["isolated-2", "isolated-text", "linked_by-invalid"],
)
def test_memories_refuses_invalid_values(db, columns):
    alloc(db)

    with pytest.raises(sqlite3.IntegrityError):
        insert_memory(db, **columns)


# ---------------------------------------------------------------- pending_exits (§5.3)


@pytest.fixture
def two_memories(db):
    """`memories` com duas linhas e um terceiro `id` alocado (o sucessor)."""
    return insert_memory(db), insert_memory(db), alloc(db)


def test_pending_exits_accepts_the_valid_shapes(db, two_memories):
    first, second, successor = two_memories

    insert_pending_exit(db, memory_id=first, kind="isolated")
    insert_pending_exit(
        db,
        memory_id=second,
        kind="superseded",
        successor_id=successor,
        successor_file="n.md",
        linked_by="read",
    )

    assert count(db, "pending_exits") == 2


def test_pending_exits_refuses_isolated_with_successor(db, two_memories):
    first, _, successor = two_memories

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_pending_exit(
            db, memory_id=first, kind="isolated", successor_id=successor, successor_file="n.md"
        )


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_pending_exits_refuses_superseded_or_merged_without_successor(db, two_memories, kind):
    first, _, _ = two_memories

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_pending_exit(db, memory_id=first, kind=kind)


def test_pending_exits_refuses_successor_id_without_successor_file(db, two_memories):
    first, _, successor = two_memories

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_pending_exit(db, memory_id=first, successor_id=successor, successor_file=None)


def test_pending_exits_refuses_successor_file_without_successor_id(db, two_memories):
    first, _, _ = two_memories

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_pending_exit(db, memory_id=first, kind="isolated", successor_file="n.md")


@pytest.mark.parametrize(
    "columns",
    [{"kind": "outro"}, {"linked_by": "outro"}],
    ids=["kind-invalid", "linked_by-invalid"],
)
def test_pending_exits_refuses_invalid_values(db, two_memories, columns):
    first, _, successor = two_memories

    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_pending_exit(
            db, memory_id=first, successor_id=successor, successor_file="n.md", **columns
        )


def test_pending_exits_refuses_memory_id_that_is_not_in_memories(db):
    head = alloc(db)

    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_pending_exit(db, memory_id=head, kind="isolated")


def test_pending_exits_refuses_successor_id_that_was_not_allocated(db, two_memories):
    first, _, _ = two_memories

    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_pending_exit(db, memory_id=first, successor_id=999, successor_file="n.md")


def test_pending_exits_refuses_a_second_row_for_the_same_memory(db, two_memories):
    first, _, _ = two_memories
    insert_pending_exit(db, memory_id=first, kind="isolated")

    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        insert_pending_exit(db, memory_id=first, kind="isolated")


# ---------------------------------------------------------------- triggers e pending_creates


@pytest.mark.parametrize("excerpts", ["[]", '["a"]', '["não", "ação"]', "[1, [2]]"])
def test_triggers_accepts_excerpts_that_are_a_json_array(db, excerpts):
    event_id = new_event(db)

    db.conn.execute(
        "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, ?, ?)",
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
        "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, ?, ?)",
        (event_id, alloc(db), excerpts),
    )

    assert "CHECK" in message


def test_triggers_refuses_unknown_event_and_unallocated_memory(db):
    event_id = new_event(db)
    memory_id = alloc(db)

    assert "FOREIGN KEY" in refuses(
        db,
        "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (999, ?, '[]')",
        (memory_id,),
    )
    assert "FOREIGN KEY" in refuses(
        db,
        "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, 999, '[]')",
        (event_id,),
    )


def test_triggers_refuses_the_same_event_and_memory_twice(db):
    event_id = new_event(db)
    memory_id = alloc(db)
    sql = "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, ?, '[]')"
    db.conn.execute(sql, (event_id, memory_id))

    assert "UNIQUE" in refuses(db, sql, (event_id, memory_id))


def test_pending_creates_refuses_unallocated_memory_id_and_collides_with(db):
    memory_id = alloc(db)

    assert "FOREIGN KEY" in refuses(
        db, "INSERT INTO pending_creates (memory_id, title) VALUES (999, 't')"
    )
    assert "FOREIGN KEY" in refuses(
        db,
        "INSERT INTO pending_creates (memory_id, title, collides_with) VALUES (?, 't', 999)",
        (memory_id,),
    )


# ---------------------------------------------------------------- ids (RF-18, D-E1-3)


def test_memory_id_is_never_reused_after_a_simulated_crash(layout):
    first = Database.open(layout, write=True)
    event_id = new_event(first)
    confirmed = first.create_memory_record("t", [Trigger(event_id, ("x",))])
    first.conn.close()  # "queda": transação confirmada, conexão fechada sem mais nada

    with Database.open(layout, write=True) as second:
        after_crash = second.create_memory_record("t", [Trigger(event_id, ("y",))])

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
        allocated = second.create_memory_record("t", [Trigger(event_id, ("x",))])

    assert allocated > last


def test_memory_ids_grow_with_each_creation(db):
    event_id = new_event(db)

    ids = [db.create_memory_record("t", [Trigger(event_id, ("x",))]) for _ in range(3)]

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


# ---------------------------------------------------------------- create_memory_record (D-E1-9)


def test_create_memory_record_allocates_id_triggers_and_pending_creates_together(db):
    first, second = new_event(db), new_event(db)

    memory_id = db.create_memory_record(
        "título sintético", [Trigger(first, ("a", "b")), Trigger(second, ("c",))]
    )

    assert db.conn.execute("SELECT id FROM memory_ids").fetchall() == [(memory_id,)]
    assert db.triggers_of(memory_id) == [Trigger(first, ("a", "b")), Trigger(second, ("c",))]
    pending = db.pending_creates()
    assert [(p.memory_id, p.title, p.collides_with) for p in pending] == [
        (memory_id, "título sintético", None)
    ]
    assert not db.conn.in_transaction
    assert db.get_memory(memory_id) is None  # ainda é um `head`: nada em `memories`


def test_create_memory_record_stores_excerpts_as_utf8_json(db):
    event_id = new_event(db)

    db.create_memory_record("t", [Trigger(event_id, ("não", "ação"))])

    raw = db.conn.execute("SELECT excerpts FROM triggers").fetchone()[0]
    assert raw == '["não", "ação"]'
    assert json.loads(raw) == ["não", "ação"]


def test_create_memory_record_keeps_collides_with(db):
    event_id = new_event(db)
    existing = db.create_memory_record("t", [Trigger(event_id, ("x",))])

    memory_id = db.create_memory_record("t", [Trigger(event_id, ("y",))], collides_with=existing)

    assert db.pending_creates()[1].collides_with == existing
    assert memory_id > existing


def test_create_memory_record_runs_in_a_single_transaction(db):
    event_id = new_event(db)
    states = []

    def hook(name):
        states.append((name, db.conn.in_transaction, counts(db)))

    db.create_memory_record("t", [Trigger(event_id, ("x",))], hook=hook)

    name, in_transaction, inside = states[0]
    assert (name, in_transaction, len(states)) == ("before_commit", True, 1)
    assert (inside["memory_ids"], inside["triggers"], inside["pending_creates"]) == (1, 1, 1)


def test_create_memory_record_undone_by_an_exception_leaves_nothing(db):
    event_id = new_event(db)
    before = counts(db)

    with pytest.raises(InjectedFailure):
        db.create_memory_record("t", [Trigger(event_id, ("x",))], hook=fail_at_commit)

    assert counts(db) == before
    assert not db.conn.in_transaction


def test_create_memory_record_with_an_invalid_second_trigger_leaves_nothing(db):
    event_id = new_event(db)
    before = counts(db)

    with pytest.raises(StorageError, match="FOREIGN KEY") as error:
        db.create_memory_record(
            SENTINEL, [Trigger(event_id, ("x",)), Trigger(999, ("y",))], collides_with=None
        )

    assert counts(db) == before
    assert SENTINEL not in str(error.value)
    assert str(db.path) in str(error.value)


def test_create_memory_record_with_an_invalid_collides_with_leaves_nothing(db):
    event_id = new_event(db)
    before = counts(db)

    with pytest.raises(StorageError, match="FOREIGN KEY"):
        db.create_memory_record("t", [Trigger(event_id, ("x",))], collides_with=999)

    assert counts(db) == before


def test_create_memory_record_after_a_failure_works_and_reuses_nothing_confirmed(db):
    event_id = new_event(db)
    with pytest.raises(InjectedFailure):
        db.create_memory_record("t", [Trigger(event_id, ("x",))], hook=fail_at_commit)

    memory_id = db.create_memory_record("t", [Trigger(event_id, ("x",))])

    assert db.triggers_of(memory_id) == [Trigger(event_id, ("x",))]
    assert count(db, "memory_ids") == 1


def test_create_memory_record_refuses_the_same_event_twice(db):
    event_id = new_event(db)
    before = counts(db)

    with pytest.raises(StorageError, match="UNIQUE"):
        db.create_memory_record("t", [Trigger(event_id, ("x",)), Trigger(event_id, ("y",))])

    assert counts(db) == before


# ---------------------------------------------------------------- record_exit (§5.8, passo 1)


def test_record_exit_superseded_inserts_memory_and_pending_exit_in_one_transaction(db):
    leaving, successor = new_head(db), new_head(db)
    states = []

    db.record_exit(
        leaving,
        kind="superseded",
        title="t-saindo",
        leaving_file="t-saindo.md",
        successor_id=successor,
        successor_file="t-novo.md",
        linked_by="ingestion",
        hook=lambda name: states.append((name, db.conn.in_transaction)),
    )

    assert states == [("before_commit", True)]
    assert db.get_memory(leaving) == MemoryRow(leaving, "t-saindo", None, False, None, None)
    assert db.get_memory(leaving).isolated is False
    assert db.pending_exits() == [
        PendingExit(leaving, "superseded", "t-saindo.md", successor, "t-novo.md", "ingestion")
    ]
    assert not db.conn.in_transaction


def test_record_exit_keeps_previous_id_and_link_of_the_leaving_memory(db):
    root, leaving, successor = new_head(db), new_head(db), new_head(db)
    db.record_exit(
        root,
        kind="isolated",
        title="raiz",
        leaving_file="raiz.md",
    )

    db.record_exit(
        leaving,
        kind="superseded",
        title="meio",
        leaving_file="meio.md",
        previous_id=root,
        memory_linked_by="read",
        successor_id=successor,
        successor_file="fim.md",
        linked_by="periodic",
    )

    assert db.get_memory(leaving) == MemoryRow(leaving, "meio", root, False, None, "read")


def test_record_exit_isolated_marks_the_memory_and_has_no_successor(db):
    leaving = new_head(db)

    db.record_exit(leaving, kind="isolated", title="t", leaving_file="t.md")

    assert db.get_memory(leaving) == MemoryRow(leaving, "t", None, True, None, None)
    assert db.get_memory(leaving).isolated is True
    assert db.pending_exits() == [PendingExit(leaving, "isolated", "t.md", None, None, None)]


def test_record_exit_merged_points_to_the_destination_and_copies_the_triggers(db):
    e1, e2, e3 = new_event(db), new_event(db), new_event(db)
    leaving = db.create_memory_record("nova", [Trigger(e1, ("a", "b")), Trigger(e2, ("c",))])
    destination = db.create_memory_record("destino", [Trigger(e3, ("d",))])

    db.record_exit(
        leaving,
        kind="merged",
        title="nova",
        leaving_file="nova.md",
        memory_linked_by="periodic",
        successor_id=destination,
        successor_file="destino.md",
        linked_by="periodic",
    )

    assert db.get_memory(leaving) == MemoryRow(
        leaving, "nova", None, False, destination, "periodic"
    )
    assert db.triggers_of(destination) == [
        Trigger(e1, ("a", "b")),
        Trigger(e2, ("c",)),
        Trigger(e3, ("d",)),
    ]
    assert db.triggers_of(leaving) == [Trigger(e1, ("a", "b")), Trigger(e2, ("c",))]
    assert db.pending_exits()[0].kind == "merged"


def test_record_exit_merged_sharing_an_event_with_the_destination_leaves_nothing(db):
    shared = new_event(db)
    leaving, destination = new_head(db, shared), new_head(db, shared)
    before = counts(db)

    with pytest.raises(StorageError, match="UNIQUE"):
        db.record_exit(
            leaving,
            kind="merged",
            title="t",
            leaving_file="t.md",
            memory_linked_by="read",
            successor_id=destination,
            successor_file="d.md",
            linked_by="read",
        )

    assert counts(db) == before


@pytest.mark.parametrize(
    "arguments",
    [
        {"kind": "isolated", "successor_id": "S", "successor_file": "s.md"},
        {"kind": "superseded"},
        {"kind": "merged", "memory_linked_by": "read"},
        {"kind": "outro"},
    ],
    ids=["isolated-with-successor", "superseded-without", "merged-without", "kind-invalid"],
)
def test_record_exit_that_breaks_a_rule_leaves_nothing(db, arguments):
    leaving, successor = new_head(db), new_head(db)
    if arguments.get("successor_id") == "S":
        arguments = {**arguments, "successor_id": successor}
    before = counts(db)

    with pytest.raises(StorageError):
        db.record_exit(leaving, title="t", leaving_file="t.md", **arguments)

    assert counts(db) == before
    assert db.get_memory(leaving) is None


def test_record_exit_of_an_unallocated_id_is_a_storage_error(db):
    with pytest.raises(StorageError, match="FOREIGN KEY"):
        db.record_exit(999, kind="isolated", title="t", leaving_file="t.md")

    assert count(db, "memories") == 0


def test_record_exit_undone_by_an_exception_leaves_nothing_including_copied_triggers(db):
    leaving, destination = new_head(db), new_head(db)
    before = counts(db)

    with pytest.raises(InjectedFailure):
        db.record_exit(
            leaving,
            kind="merged",
            title="t",
            leaving_file="t.md",
            memory_linked_by="read",
            successor_id=destination,
            successor_file="d.md",
            linked_by="read",
            hook=fail_at_commit,
        )

    assert counts(db) == before
    assert not db.conn.in_transaction


def test_record_exit_twice_for_the_same_memory_is_a_storage_error(db):
    leaving = new_head(db)
    db.record_exit(leaving, kind="isolated", title="t", leaving_file="t.md")

    with pytest.raises(StorageError):
        db.record_exit(leaving, kind="isolated", title="t", leaving_file="t.md")

    assert count(db, "memories") == 1


# ---------------------------------------------------------------- apagar linhas pendentes


def test_delete_pending_create_removes_only_that_row(db):
    first, second = new_head(db), new_head(db)

    db.delete_pending_create(first)

    assert [p.memory_id for p in db.pending_creates()] == [second]
    assert count(db, "triggers") == 2  # o `trigger` não some: é imutável


def test_delete_pending_exit_removes_only_that_row(db):
    first, second = new_head(db), new_head(db)
    for memory_id in (first, second):
        db.record_exit(memory_id, kind="isolated", title="t", leaving_file="t.md")

    db.delete_pending_exit(first)

    assert [p.memory_id for p in db.pending_exits()] == [second]
    assert count(db, "memories") == 2  # a `memory` não some: é imutável


@pytest.mark.parametrize("method", ["delete_pending_create", "delete_pending_exit"])
def test_delete_pending_row_that_does_not_exist_is_a_storage_error(db, method):
    with pytest.raises(StorageError, match="no row in pending_"):
        getattr(db, method)(999)

    assert not db.conn.in_transaction


# ---------------------------------------------------------------- consultas


def test_triggers_of_is_ordered_by_event_and_empty_for_an_unknown_id(db):
    low, high = new_event(db), new_event(db)
    memory_id = db.create_memory_record("t", [Trigger(high, ("b",)), Trigger(low, ("a",))])

    assert [t.event_id for t in db.triggers_of(memory_id)] == [low, high]
    assert db.triggers_of(999) == []


def test_get_memory_of_an_unknown_id_is_none(db):
    assert db.get_memory(1) is None


def test_pending_lists_are_ordered_by_memory_id(db):
    ids = [new_head(db) for _ in range(3)]
    for memory_id in reversed(ids):
        db.record_exit(memory_id, kind="isolated", title="t", leaving_file="t.md")

    assert [p.memory_id for p in db.pending_creates()] == ids
    assert [p.memory_id for p in db.pending_exits()] == ids


def test_a_failing_query_is_a_storage_error_with_the_path(db):
    db.conn.execute("DROP TRIGGER events_no_update")  # nenhuma consulta depende disso
    db.conn.execute("ALTER TABLE events RENAME TO eventos_renomeada")

    with pytest.raises(StorageError, match="no such table") as error:
        db.get_event(1)

    assert str(db.path) in str(error.value)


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
