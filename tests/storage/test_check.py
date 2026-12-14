"""`check` (PRD E1, §5.0, M1.8): confere a integridade sem alterar nada.

O estado rico (`head`s com `previous`, `memories` `superseded`, `isolated` e `merged`) é montado
com a API (`Store`); cada teste de problema o corrompe **de propósito**, executando SQL direto pelo
`sqlite3` (desligando `foreign_keys` ou os gatilhos de imutabilidade quando preciso), e confere que
o resultado é exatamente o `code` esperado e nenhum outro. Os textos de `title`, `event` e
`excerpt` usados aqui são sintéticos e não podem aparecer em nenhum `detail` (§5.11).
"""

import hashlib
import os
import shutil
import sqlite3
import stat
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pytest

from llm_memory.storage import Layout, StorageError, Store, Trigger
from llm_memory.storage.check import CODES, Problem, check

TITLES = (
    "Ana Lives In Santos",
    "Chain Old",
    "Chain Mid",
    "Chain New",
    "Isolated Memory",
    "Merged Away",
    "Merge Target",
    "Lone Head",
)
LEAK_MARKER = "sentinel"  # nos textos de `event` e de `excerpt`; os `title`s estão em TITLES
RECEIVED_AT = "2026-12-13T00:00:00Z"


@dataclass(frozen=True)
class Rich:
    """Os `id`s do estado rico."""

    a: int  # head, dois `excerpt`s
    b: int  # head com o mesmo `title` de `a` (`title` repetido não é colisão)
    c1: int  # superseded por c2 (em memories)
    c2: int  # superseded por c3, com previous = c1 (em memories)
    c3: int  # head com previous = c2
    i1: int  # isolated (em memories)
    m1: int  # merged em d1 (em memories)
    d1: int  # head que recebeu os `trigger`s de m1
    lone: int  # head sem relação com os demais


def new_event(store: Store, text: str = "sentinel event text") -> int:
    return store.add_event(text, None, None, RECEIVED_AT)


def make_head(store: Store, title: str, *excerpts: str) -> int:
    texts = excerpts or ("sentinel excerpt text",)
    return store.create_head(title, triggers=[Trigger(new_event(store), texts, "d", False)])


def build_rich(home: Path) -> Rich:
    with Store.open(Layout(home)) as store:
        a = make_head(store, "Ana Lives In Santos", "sentinel excerpt a", "sentinel\nsecond line")
        b = make_head(store, "Ana Lives In Santos")
        c1 = make_head(store, "Chain Old")
        c2 = make_head(store, "Chain Mid")
        store.exit_surface(c1, kind="superseded", successor=c2, linked_by="ingestion")
        c3 = make_head(store, "Chain New")
        store.exit_surface(c2, kind="superseded", successor=c3, linked_by="periodic")
        i1 = make_head(store, "Isolated Memory")
        store.exit_surface(i1, kind="isolated")
        m1 = make_head(store, "Merged Away")
        d1 = make_head(store, "Merge Target")
        store.exit_surface(m1, kind="merged", successor=d1, linked_by="periodic")
        lone = make_head(store, "Lone Head")
    return Rich(a, b, c1, c2, c3, i1, m1, d1, lone)


@pytest.fixture(scope="module")
def rich_template(tmp_path_factory) -> tuple[Path, Rich]:
    home = tmp_path_factory.mktemp("rich") / "data"
    return home, build_rich(home)


@pytest.fixture
def rich(rich_template, tmp_path) -> Rich:
    """Uma cópia nova do estado rico em `tmp_path / "data"` (use `home`)."""
    template, ids = rich_template
    shutil.copytree(template, tmp_path / "data")
    return ids


@pytest.fixture
def home(tmp_path) -> Path:
    return tmp_path / "data"


# ---------------------------------------------------------------------- ajudantes


def mutate_db(
    home: Path,
    action: Callable[[sqlite3.Connection], object],
    *,
    foreign_keys: bool = True,
    drop_triggers: tuple[str, ...] = (),
) -> None:
    """Corrompe o banco de propósito, por uma conexão própria (sem passar pela API)."""
    with closing(sqlite3.connect(home / "memory.db", isolation_level=None)) as conn:
        conn.execute(f"PRAGMA foreign_keys={'ON' if foreign_keys else 'OFF'}")
        for name in drop_triggers:
            conn.execute(f"DROP TRIGGER {name}")
        action(conn)


def event_ids(home: Path) -> list[int]:
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        return [row[0] for row in conn.execute("SELECT id FROM events ORDER BY id")]


def assert_no_leak(problems: list[Problem]) -> None:
    """Nenhum `title`, texto de `event` ou de `excerpt` em `detail` (§5.11)."""
    for problem in problems:
        assert LEAK_MARKER not in problem.detail
        for title in TITLES:
            assert title not in problem.detail


def assert_only(home: Path, code: str, *fragments: str, count: int = 1) -> list[Problem]:
    """O `check` devolve `count` problemas, todos de `code`, e o `detail` traz os fragmentos."""
    problems = check(home)

    assert [problem.code for problem in problems] == [code] * count
    for fragment in fragments:
        assert all(fragment in problem.detail for problem in problems), (fragment, problems)
    assert_no_leak(problems)
    return problems


def tree(home: Path) -> dict[str, str | None]:
    """Nome e hash de tudo o que há sob `home` (`None` para pasta)."""
    return {
        str(path.relative_to(home)): None
        if path.is_dir()
        else hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(home.rglob("*"))
    }


# ---------------------------------------------------------------------- estado limpo


def test_codes_are_the_nine_of_the_spec_in_order():
    assert CODES == (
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


def test_a_clean_rich_state_has_no_problems(rich, home):
    assert check(home) == []


def test_a_new_empty_database_has_no_problems(home):
    with Store.open(Layout(home)):
        pass

    assert check(home) == []


def test_a_merge_destination_that_left_the_surface_is_not_a_broken_merge(rich, home):
    with Store.open(Layout(home)) as store:
        newer = make_head(store, "Fresh Head")
        store.exit_surface(rich.d1, kind="superseded", successor=newer, linked_by="ingestion")

    assert check(home) == []


# ---------------------------------------------------------------------- pasta ou banco ausente


def test_a_missing_data_folder_is_a_storage_error_and_nothing_is_created(tmp_path):
    missing = tmp_path / "missing"

    with pytest.raises(StorageError, match="data folder does not exist"):
        check(missing)

    assert not missing.exists()
    assert list(tmp_path.iterdir()) == []


def test_a_missing_database_is_a_storage_error_and_nothing_is_created(home):
    home.mkdir()

    with pytest.raises(StorageError, match="not initialized: memory.db not found"):
        check(home)

    assert list(home.iterdir()) == []


def test_a_missing_database_with_a_journal_is_still_not_initialized(home):
    home.mkdir()
    (home / "memory.db-journal").write_bytes(b"x")

    with pytest.raises(StorageError, match="not initialized"):
        check(home)


def test_a_relative_home_is_resolved(rich, home, monkeypatch):
    monkeypatch.chdir(home.parent)

    assert check(Path("data")) == []


def test_a_data_folder_that_is_a_file_is_a_storage_error(tmp_path):
    file = tmp_path / "data"
    file.write_bytes(b"x")

    with pytest.raises(StorageError, match="data folder does not exist"):
        check(file)


# ---------------------------------------------------------------------- um teste por code


def test_hot_journal_is_reported_and_the_database_is_not_opened(rich, home):
    (home / "memory.db-journal").write_bytes(b"journal bytes")

    problems = assert_only(home, "hot_journal", "memory.db-journal")

    assert "not opened" in problems[0].detail


def test_hot_journal_does_not_open_a_database_that_would_not_open(rich, home):
    (home / "memory.db").write_bytes(b"this is not a database " * 20)
    (home / "memory.db-journal").write_bytes(b"journal bytes")

    assert_only(home, "hot_journal")


def test_hot_journal_alone_is_reported_even_over_a_corrupted_database(rich, home):
    mutate_db(
        home,
        lambda conn: conn.execute(
            "INSERT INTO memories (id, title, isolated) VALUES (?, 'x', 1)", (rich.a,)
        ),
    )
    (home / "memory.db-journal").write_bytes(b"journal bytes")

    assert_only(home, "hot_journal")


def test_sqlite_integrity_reports_a_foreign_key_violation(rich, home):
    def action(conn):
        conn.execute(
            "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
            "VALUES (999999, ?, '[]', 'd', 0)",
            (rich.c1,),
        )

    mutate_db(home, action, foreign_keys=False)

    assert_only(home, "sqlite_integrity", "foreign_key_check", "triggers", "events")


def test_sqlite_integrity_reports_a_head_whose_previous_is_not_in_memories(rich, home):
    def action(conn):
        conn.execute(
            "UPDATE heads SET previous_id = ?, linked_by = 'ingestion' WHERE id = ?",
            (rich.lone, rich.b),
        )

    mutate_db(home, action, foreign_keys=False)

    assert_only(home, "sqlite_integrity", "foreign_key_check", "heads", "memories")


def test_sqlite_integrity_reports_what_integrity_check_finds(rich, home):
    def action(conn):  # o índice passa a ter outra definição que o conteúdo gravado
        conn.execute("PRAGMA writable_schema=ON")
        conn.execute(
            "UPDATE sqlite_master SET sql = 'CREATE INDEX heads_title ON heads(id)' "
            "WHERE name = 'heads_title'"
        )

    mutate_db(home, action)

    problems = check(home)

    assert {problem.code for problem in problems} == {"sqlite_integrity"}
    assert all("integrity_check: row" in p.detail for p in problems)
    assert all("heads_title" in p.detail for p in problems)
    assert_no_leak(problems)


def test_sqlite_integrity_reports_a_file_that_is_not_a_database(rich, home):
    (home / "memory.db").write_bytes(b"this is not a database " * 20)

    assert_only(home, "sqlite_integrity", "cannot read the database", "not a database")


def test_sqlite_integrity_reports_a_table_that_cannot_be_read(rich, home):
    mutate_db(home, lambda conn: conn.execute("DROP TABLE heads"), foreign_keys=False)

    assert_only(home, "sqlite_integrity", "cannot read the database", "heads")


@pytest.mark.parametrize("version", [0, 1, 2, 3, 5])
def test_unknown_schema_version_is_reported(rich, home, version):
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        conn.execute(f"PRAGMA user_version = {version}")

    assert_only(home, "unknown_schema_version", f"user_version is {version}", "expected 4")


def test_unknown_schema_version_skips_the_other_checks(rich, home):
    mutate_db(
        home,
        lambda conn: conn.execute("DELETE FROM triggers WHERE memory_id = ?", (rich.lone,)),
        drop_triggers=("triggers_no_delete",),
    )
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        conn.execute("PRAGMA user_version = 5")

    assert_only(home, "unknown_schema_version")


def test_head_in_depths_reports_an_id_in_heads_and_in_memories(rich, home):
    mutate_db(
        home,
        lambda conn: conn.execute(
            "INSERT INTO memories (id, title, isolated) VALUES (?, 'x', 1)", (rich.a,)
        ),
    )

    assert_only(home, "head_in_depths", f"head {rich.a} is also in memories")


def test_head_in_depths_reports_each_head_in_id_order(rich, home):
    def action(conn):
        for memory_id in (rich.lone, rich.a):
            conn.execute(
                "INSERT INTO memories (id, title, isolated) VALUES (?, 'x', 1)", (memory_id,)
            )

    mutate_db(home, action)

    problems = assert_only(home, "head_in_depths", count=2)

    assert [p.detail for p in problems] == [
        f"head {rich.a} is also in memories",
        f"head {rich.lone} is also in memories",
    ]


def test_lost_chain_reports_a_superseded_memory_that_nobody_points_to(rich, home):
    # c3 deixa de apontar para c2: c2 (superada) fica sem sucessor.
    mutate_db(
        home,
        lambda conn: conn.execute(
            "UPDATE heads SET previous_id = NULL, linked_by = NULL WHERE id = ?", (rich.c3,)
        ),
    )

    assert_only(home, "lost_chain", f"memory {rich.c2} was superseded")


def test_lost_chain_does_not_report_isolated_or_merged_memories(rich, home):
    # i1 (isolated) e m1 (merged) não têm quem os aponte e não são cadeia perdida.
    assert check(home) == []


def test_broken_merge_reports_a_destination_that_is_neither_a_head_nor_in_memories(rich, home):
    def action(conn):
        gone = conn.execute("INSERT INTO memory_ids DEFAULT VALUES").lastrowid
        conn.execute("UPDATE memories SET merged_into = ? WHERE id = ?", (gone, rich.m1))

    mutate_db(home, action, drop_triggers=("memories_no_update",))

    assert_only(home, "broken_merge", f"memory {rich.m1} is merged into", "neither a head nor")


def test_broken_merge_reports_a_trigger_that_is_missing_at_the_destination(rich, home):
    def action(conn):
        conn.execute(
            "DELETE FROM triggers WHERE memory_id = ? AND event_id IN "
            "(SELECT event_id FROM triggers WHERE memory_id = ?)",
            (rich.d1, rich.m1),
        )

    mutate_db(home, action, drop_triggers=("triggers_no_delete",))

    assert_only(home, "broken_merge", f"memory {rich.m1} is merged into {rich.d1}", "missing")


def test_broken_merge_reports_a_trigger_with_different_excerpts_at_the_destination(rich, home):
    def action(conn):
        conn.execute(
            "UPDATE triggers SET excerpts = '[\"outro\"]' WHERE memory_id = ? AND event_id IN "
            "(SELECT event_id FROM triggers WHERE memory_id = ?)",
            (rich.d1, rich.m1),
        )

    mutate_db(home, action, drop_triggers=("triggers_no_update",))

    assert_only(home, "broken_merge", f"memory {rich.m1} is merged into {rich.d1}", "different")


def test_broken_merge_reports_a_trigger_with_a_different_description_at_the_destination(rich, home):
    def action(conn):
        conn.execute(
            "UPDATE triggers SET description = 'outra' WHERE memory_id = ? AND event_id IN "
            "(SELECT event_id FROM triggers WHERE memory_id = ?)",
            (rich.d1, rich.m1),
        )

    mutate_db(home, action, drop_triggers=("triggers_no_update",))

    assert_only(home, "broken_merge", f"memory {rich.m1} is merged into {rich.d1}", "different")


def test_broken_merge_reports_a_trigger_with_a_different_paraphrase_mark_at_the_destination(
    rich, home
):
    def action(conn):
        conn.execute(
            "UPDATE triggers SET paraphrase = 1 WHERE memory_id = ? AND event_id IN "
            "(SELECT event_id FROM triggers WHERE memory_id = ?)",
            (rich.d1, rich.m1),
        )

    mutate_db(home, action, drop_triggers=("triggers_no_update",))

    assert_only(home, "broken_merge", f"memory {rich.m1} is merged into {rich.d1}", "different")


def test_head_without_trigger_reports_a_head_with_no_trigger(rich, home):
    def action(conn):
        # o `event` do `head` continua com um `trigger` (para o outro `head`): só um problema
        event_id = conn.execute(
            "SELECT event_id FROM triggers WHERE memory_id = ?", (rich.lone,)
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
            "VALUES (?, ?, '[]', 'd', 0)",
            (event_id, rich.a),
        )
        conn.execute("DELETE FROM triggers WHERE memory_id = ?", (rich.lone,))

    mutate_db(home, action, drop_triggers=("triggers_no_delete",))

    assert_only(home, "head_without_trigger", f"head {rich.lone} has no trigger")


def test_orphan_trigger_reports_triggers_of_an_id_that_is_neither_a_head_nor_in_memories(
    rich, home
):
    def action(conn):
        orphan = conn.execute("INSERT INTO memory_ids DEFAULT VALUES").lastrowid
        events = [row[0] for row in conn.execute("SELECT id FROM events ORDER BY id LIMIT 2")]
        for event_id in events:
            conn.execute(
                "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
                "VALUES (?, ?, '[]', 'd', 0)",
                (event_id, orphan),
            )

    mutate_db(home, action)

    problems = assert_only(home, "orphan_trigger", "neither a head nor in memories")

    assert "events [1, 2]" in problems[0].detail


def test_event_without_trigger_reports_an_event_that_no_trigger_points_to(rich, home):
    mutate_db(
        home,
        lambda conn: conn.execute(
            "INSERT INTO events (text, received_at) VALUES ('sentinel lone event', ?)",
            (RECEIVED_AT,),
        ),
    )
    event_id = event_ids(home)[-1]

    problems = assert_only(home, "event_without_trigger", f"event {event_id} has no trigger")

    assert problems[0].detail == f"event {event_id} has no trigger"


def test_event_without_trigger_reports_each_event_in_id_order_and_nothing_else(rich, home):
    def action(conn):
        for _ in range(3):
            conn.execute(
                "INSERT INTO events (text, received_at) VALUES ('sentinel lone event', ?)",
                (RECEIVED_AT,),
            )

    mutate_db(home, action)
    ids = event_ids(home)[-3:]

    problems = assert_only(home, "event_without_trigger", count=3)

    assert [problem.detail for problem in problems] == [
        f"event {event_id} has no trigger" for event_id in ids
    ]


def test_an_event_alone_after_add_event_is_reported_after_a_clean_state(tmp_path):
    home = tmp_path / "data"
    with Store.open(Layout(home)) as store:
        store.add_event_with_heads(
            "Ana lives in Santos", None, None, RECEIVED_AT, [("T", "d", ["Ana"], False)]
        )
        assert check(home) == []
        lone = new_event(store)

    assert check(home) == [Problem("event_without_trigger", f"event {lone} has no trigger")]


def test_a_joint_write_leaves_no_problem_for_check(tmp_path):
    home = tmp_path / "data"
    with Store.open(Layout(home)) as store:
        store.add_event_with_heads(
            "Ana lives in Santos. Bia lives in Recife.",
            None,
            None,
            RECEIVED_AT,
            [
                ("Ana lives in Santos.", "d", ["Ana lives in Santos"], False),
                ("Bia lives in Recife.", "d", ["Bia"], False),
            ],
        )

    assert check(home) == []


def test_problems_come_ordered_by_code_and_then_by_id(rich, home):
    def action(conn):
        conn.execute("INSERT INTO memories (id, title, isolated) VALUES (?, 'x', 1)", (rich.a,))
        conn.execute("DELETE FROM triggers WHERE memory_id = ?", (rich.lone,))
        conn.execute(
            "UPDATE heads SET previous_id = NULL, linked_by = NULL WHERE id = ?", (rich.c3,)
        )

    mutate_db(home, action, drop_triggers=("triggers_no_delete",))

    assert [problem.code for problem in check(home)] == [
        "head_in_depths",
        "lost_chain",
        "head_without_trigger",
        "event_without_trigger",
    ]


# ---------------------------------------------------------------------- só leitura


def corrupt_a_lot(home: Path, rich: Rich) -> None:
    def action(conn):
        conn.execute("INSERT INTO memories (id, title, isolated) VALUES (?, 'x', 1)", (rich.a,))
        conn.execute("DELETE FROM triggers WHERE memory_id = ?", (rich.lone,))
        orphan = conn.execute("INSERT INTO memory_ids DEFAULT VALUES").lastrowid
        conn.execute(
            "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
            "VALUES (1, ?, '[]', 'd', 0)",
            (orphan,),
        )

    mutate_db(home, action, drop_triggers=("triggers_no_delete",))


def test_the_database_is_opened_read_only(rich, home, monkeypatch):
    uris = []
    real_connect = sqlite3.connect

    def connect(*args, **kwargs):
        uris.append(args[0])
        return real_connect(*args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", connect)

    check(home)

    assert len(uris) == 1
    assert uris[0].startswith("file:///") and uris[0].endswith("memory.db?mode=ro")


@pytest.mark.parametrize("state", ["clean", "corrupted", "hot_journal", "database_not_readable"])
def test_check_changes_nothing_and_creates_nothing(rich, home, state):
    if state == "corrupted":
        corrupt_a_lot(home, rich)
    if state == "hot_journal":
        (home / "memory.db-journal").write_bytes(b"journal bytes")
    if state == "database_not_readable":
        (home / "memory.db").write_bytes(b"this is not a database " * 20)
    before = tree(home)

    problems = check(home)

    assert (problems == []) == (state == "clean")
    assert tree(home) == before


def test_check_changes_nothing_with_a_hot_journal_and_a_corrupted_state(rich, home):
    corrupt_a_lot(home, rich)
    (home / "memory.db-journal").write_bytes(b"journal bytes")
    before = tree(home)

    problems = check(home)

    assert [problem.code for problem in problems] == ["hot_journal"]
    assert tree(home) == before


def test_a_corrupted_state_reports_each_problem_without_leaking_text(rich, home):
    corrupt_a_lot(home, rich)

    problems = check(home)

    assert [problem.code for problem in problems] == [
        "head_in_depths",
        "head_without_trigger",
        "orphan_trigger",
        "event_without_trigger",
    ]
    assert_no_leak(problems)


def test_check_works_on_a_database_marked_read_only(rich, home):
    database = home / "memory.db"
    os.chmod(database, stat.S_IREAD)
    try:
        assert check(home) == []
    finally:
        os.chmod(database, stat.S_IREAD | stat.S_IWRITE)
