"""`check` (PRD E1, §5.9, M1.6): confere a integridade sem alterar nada.

O estado rico (heads com `previous` e `collides_with`, `memories` `superseded`, `isolated` e
`merged`) é montado com a API (`Store`); cada teste de problema o corrompe **de propósito**,
escrevendo arquivos ou executando SQL direto pelo `sqlite3`, e confere que o resultado é
exatamente o `code` esperado e nenhum outro. Os textos de `title`, `event` e `excerpt` usados aqui
são sintéticos e não podem aparecer em nenhum `detail` (§5.11).
"""

import hashlib
import json
import os
import shutil
import sqlite3
import stat
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pytest

from llm_memory.storage import Head, Layout, StorageError, Store, Trigger
from llm_memory.storage.check import CODES, Problem, check
from llm_memory.storage.filenames import file_name
from llm_memory.storage.head_format import render

TITLES = (
    "Ana Lives In Santos",
    "Chain Old",
    "Chain Mid",
    "Chain New",
    "Isolated Memory",
    "Merged Away",
    "Merge Target",
    "Fresh Old",
    "Fresh New",
    "Fresh Head",
)
LEAK_MARKER = "sentinel"  # nos textos de `event` e de `excerpt`; os `title`s estão em TITLES
RECEIVED_AT = "2026-12-13T00:00:00Z"


class Crash(Exception):
    """Queda injetada pelo teste."""


def crash_at(point: str) -> Callable[[str], None]:
    def hook(name: str) -> None:
        if name == point:
            raise Crash(name)

    return hook


@dataclass(frozen=True)
class Rich:
    """Os `id`s do estado rico."""

    a: int  # head `ana-lives-in-santos.md`
    b: int  # head com o mesmo `title` de `a`, `collides_with = a`, nome com sufixo
    c1: int  # superseded por c2 (em memories)
    c2: int  # superseded por c3, com previous = c1 (em memories)
    c3: int  # head com previous = c2
    i1: int  # isolated (em memories)
    m1: int  # merged em d1 (em memories)
    d1: int  # head que recebeu os events de m1

    @property
    def a_name(self) -> str:
        return "ana-lives-in-santos.md"

    @property
    def b_name(self) -> str:
        return f"ana-lives-in-santos ({self.b}).md"


def new_event(store: Store, text: str = "sentinel event text") -> int:
    return store.add_event(text, None, None, RECEIVED_AT)


def make_head(store: Store, title: str, *excerpts: str, collides_with: int | None = None) -> int:
    texts = excerpts or ("sentinel excerpt text",)
    return store.create_head(
        title, triggers=[Trigger(new_event(store), texts)], collides_with=collides_with
    )


def build_rich(home: Path) -> Rich:
    with Store.open(Layout(home)) as store:
        a = make_head(store, "Ana Lives In Santos", "sentinel excerpt a", "sentinel\nsecond line")
        b = make_head(store, "Ana Lives In Santos", collides_with=a)
        c1 = make_head(store, "Chain Old")
        c2 = make_head(store, "Chain Mid")
        store.exit_surface(c1, kind="superseded", successor=c2, linked_by="ingestion")
        c3 = make_head(store, "Chain New")
        store.exit_surface(c2, kind="superseded", successor=c3, linked_by="read")
        i1 = make_head(store, "Isolated Memory")
        store.exit_surface(i1, kind="isolated")
        m1 = make_head(store, "Merged Away")
        d1 = make_head(store, "Merge Target")
        store.exit_surface(m1, kind="merged", successor=d1, linked_by="periodic")
    return Rich(a, b, c1, c2, c3, i1, m1, d1)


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


def heads_dir(home: Path) -> Path:
    return home / "heads"


def read_text(home: Path, name: str) -> str:
    return (heads_dir(home) / name).read_bytes().decode("utf-8")


def write_text(home: Path, name: str, text: str) -> None:
    (heads_dir(home) / name).write_bytes(text.encode("utf-8"))


def edit_head(home: Path, name: str, old: str, new: str) -> None:
    text = read_text(home, name)
    assert text.count(old) == 1, f"{old!r} must occur once in {name}"
    write_text(home, name, text.replace(old, new))


def drop_lines(home: Path, name: str, *prefixes: str) -> None:
    lines = read_text(home, name).splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith(prefixes)]
    assert len(kept) == len(lines) - len(prefixes)
    write_text(home, name, "".join(kept))


def mutate_db(
    home: Path,
    action: Callable[[sqlite3.Connection], None],
    *,
    foreign_keys: bool = True,
    ignore_check: bool = False,
) -> None:
    """Corrompe o banco de propósito, por uma conexão comum (nunca pela `Store`)."""
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        conn.execute(f"PRAGMA foreign_keys={'ON' if foreign_keys else 'OFF'}")
        if ignore_check:
            conn.execute("PRAGMA ignore_check_constraints=ON")
        action(conn)
        conn.commit()


def allocate(conn: sqlite3.Connection) -> int:
    return conn.execute("INSERT INTO memory_ids DEFAULT VALUES").lastrowid


def first_event(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT MIN(id) FROM events").fetchone()[0]


def restore_head_file(home: Path, memory_id: int, title: str) -> None:
    """Recria o `.md` de uma `memory` que já saiu da `surface`, como o `recovery` o apagou."""
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        rows = conn.execute(
            "SELECT event_id, excerpts FROM triggers WHERE memory_id = ? ORDER BY event_id",
            (memory_id,),
        ).fetchall()
    triggers = [Trigger(event_id, tuple(json.loads(excerpts))) for event_id, excerpts in rows]
    head = Head(memory_id, title, None, None, None, tuple(t.event_id for t in triggers), False)
    write_text(home, file_name(title), render(head, triggers))


def assert_no_leak(problems: list[Problem]) -> None:
    """Nenhum `detail` traz `title` nem texto de `event` ou de `excerpt` (§5.11)."""
    for problem in problems:
        assert problem.code in CODES
        assert LEAK_MARKER not in problem.detail.lower()
        assert not any(title in problem.detail for title in TITLES)
        assert problem.detail == problem.detail.strip() and "\n" not in problem.detail


def assert_only(home: Path, code: str, *needles: str) -> list[Problem]:
    """`check` devolve exatamente um problema, com este `code`, e o `detail` traz os `needles`."""
    problems = check(home)
    assert [problem.code for problem in problems] == [code]
    for needle in needles:
        assert needle in problems[0].detail
    assert_no_leak(problems)
    return problems


def tree(home: Path) -> dict[str, tuple[str, int, int] | None]:
    """Cada arquivo (hash, tamanho, mtime) e cada pasta (`None`) sob `home`, por caminho."""
    state: dict[str, tuple[str, int, int] | None] = {}
    for path in sorted(home.rglob("*")):
        key = path.relative_to(home).as_posix()
        if path.is_dir():
            state[key] = None
        else:
            info = path.stat()
            state[key] = (
                hashlib.sha256(path.read_bytes()).hexdigest(),
                info.st_size,
                info.st_mtime_ns,
            )
    return state


# ---------------------------------------------------------------------- sem problemas


def test_rich_clean_state_has_no_problems(rich, home):
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        superseded = conn.execute(
            "SELECT COUNT(*) FROM memories WHERE isolated = 0 AND merged_into IS NULL"
        ).fetchone()[0]
        isolated = conn.execute("SELECT COUNT(*) FROM memories WHERE isolated = 1").fetchone()[0]
        merged = conn.execute(
            "SELECT COUNT(*) FROM memories WHERE merged_into IS NOT NULL"
        ).fetchone()[0]
        previous_in_memories = conn.execute(
            "SELECT COUNT(*) FROM memories WHERE previous_id IS NOT NULL"
        ).fetchone()[0]
        pending = conn.execute(
            "SELECT (SELECT COUNT(*) FROM pending_creates) + (SELECT COUNT(*) FROM pending_exits)"
        ).fetchone()[0]
    names = sorted(path.name for path in heads_dir(home).iterdir())

    assert (superseded, isolated, merged, previous_in_memories, pending) == (2, 1, 1, 1, 0)
    assert names == sorted([rich.a_name, rich.b_name, "chain-new.md", "merge-target.md"])
    assert f"collides_with: {rich.a}\n" in read_text(home, rich.b_name)
    assert f"previous: {rich.c2}\n" in read_text(home, "chain-new.md")
    assert "- sentinel\n  second line\n" in read_text(home, rich.a_name)

    assert check(home) == []


def test_an_empty_database_with_an_empty_heads_folder_has_no_problems(home):
    Store.open(Layout(home)).close()

    assert check(home) == []


def test_the_rich_state_stays_clean_after_the_recovery(rich, home):
    with Store.open(Layout(home)) as store:
        assert store.recovery_report.did_nothing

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


def test_hot_journal_skips_the_database_checks_but_keeps_the_heads_folder_checks(rich, home):
    (home / "memory.db-journal").write_bytes(b"journal bytes")
    (heads_dir(home) / "left.md.tmp").write_bytes(b"")
    shutil.copy(
        heads_dir(home) / rich.a_name, heads_dir(home) / f"ana-lives-in-santos ({rich.a}).md"
    )

    codes = [problem.code for problem in check(home)]

    assert codes == ["hot_journal", "leftover_temp_file", "head_duplicate_id"]


def test_sqlite_integrity_reports_a_foreign_key_violation(rich, home):
    def action(conn):
        conn.execute(
            "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (999999, ?, '[]')",
            (rich.c1,),
        )

    mutate_db(home, action, foreign_keys=False)

    assert_only(home, "sqlite_integrity", "foreign_key_check", "triggers", "events")


def test_sqlite_integrity_reports_what_integrity_check_finds(rich, home):
    def action(conn):  # o índice passa a ter outra definição que o conteúdo gravado
        conn.execute("PRAGMA writable_schema=ON")
        conn.execute(
            "UPDATE sqlite_master SET sql = 'CREATE INDEX memories_previous ON memories(title)' "
            "WHERE name = 'memories_previous'"
        )

    mutate_db(home, action)

    problems = check(home)

    assert {problem.code for problem in problems} == {"sqlite_integrity"}
    assert all("integrity_check: row" in p.detail for p in problems)
    assert all("memories_previous" in p.detail for p in problems)
    assert_no_leak(problems)


def test_sqlite_integrity_reports_a_file_that_is_not_a_database(rich, home):
    (home / "memory.db").write_bytes(b"this is not a database " * 20)

    assert_only(home, "sqlite_integrity", "cannot read the database", "not a database")


def test_sqlite_integrity_reports_a_table_that_cannot_be_read(rich, home):
    mutate_db(home, lambda conn: conn.execute("DROP TABLE pending_exits"))

    assert_only(home, "sqlite_integrity", "cannot read the database", "pending_exits")


@pytest.mark.parametrize("version", [0, 2])
def test_unknown_schema_version_is_reported(rich, home, version):
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        conn.execute(f"PRAGMA user_version = {version}")

    assert_only(home, "unknown_schema_version", f"user_version is {version}", "expected 1")


def test_unknown_schema_version_skips_the_database_checks_but_keeps_the_heads_folder_checks(
    rich, home
):
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        conn.execute("INSERT INTO pending_creates (memory_id, title) VALUES (1, 'x')")
        conn.commit()
        conn.execute("PRAGMA user_version = 3")
    (heads_dir(home) / "left.md.tmp").write_bytes(b"")

    codes = [problem.code for problem in check(home)]

    assert codes == ["unknown_schema_version", "leftover_temp_file"]


def test_head_malformed_reports_an_md_that_the_strict_parse_refuses(rich, home):
    edit_head(home, rich.a_name, "consolidated: false", "consolidated: maybe")

    assert_only(home, "head_malformed", rich.a_name, "consolidated")


def test_head_malformed_reports_a_file_name_that_is_not_the_name_of_its_title(rich, home):
    (heads_dir(home) / rich.a_name).rename(heads_dir(home) / "unrelated-name.md")

    assert_only(home, "head_malformed", "unrelated-name.md", f"head {rich.a}")


def test_head_malformed_accepts_both_names_of_the_title(rich, home):
    # `a` com o nome natural e `b` com o sufixo ` (<id>)`: o estado rico já tem os dois
    assert {path.name for path in heads_dir(home).iterdir()} >= {rich.a_name, rich.b_name}

    assert check(home) == []


def test_head_malformed_reports_the_name_of_another_head_s_suffix_as_wrong(rich, home):
    # o sufixo carrega o `id`: `<stem> (<outro id>).md` não é nome deste `head`
    (heads_dir(home) / rich.b_name).rename(heads_dir(home) / f"ana-lives-in-santos ({rich.a}).md")

    assert_only(home, "head_malformed", f"ana-lives-in-santos ({rich.a}).md")


def test_head_malformed_reports_invalid_utf8(rich, home):
    (heads_dir(home) / rich.a_name).write_bytes(b"---\n\xff\xfe\n")

    assert_only(home, "head_malformed", "UTF-8")


def test_head_malformed_reports_a_file_that_is_not_md_nor_md_tmp(rich, home):
    (heads_dir(home) / "notes.txt").write_bytes(b"x")

    assert_only(home, "head_malformed", "notes.txt", "not a head file")


def test_head_malformed_reports_an_md_with_an_uppercase_extension(rich, home):
    (heads_dir(home) / "OTHER.MD").write_bytes(b"x")

    assert_only(home, "head_malformed", "OTHER.MD", "not a head file")


def test_head_malformed_reports_a_folder_named_like_an_md(rich, home):
    (heads_dir(home) / "folder.md").mkdir()

    assert_only(home, "head_malformed", "folder.md", "not a regular file")


def test_head_malformed_reports_a_file_that_cannot_be_read(rich, home, monkeypatch):
    original = Path.read_bytes

    def read_bytes(path: Path) -> bytes:
        if path.name == rich.a_name:
            raise PermissionError(13, "Permission denied")
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)

    assert_only(home, "head_malformed", rich.a_name, "cannot read the file")


def test_head_malformed_reports_a_missing_heads_folder_and_nothing_else(rich, home):
    shutil.rmtree(heads_dir(home))

    problems = assert_only(home, "head_malformed", "cannot list the heads folder")

    assert "heads/" in problems[0].detail


def test_a_malformed_head_makes_the_set_of_heads_unknown_and_skips_the_checks_that_need_it(
    rich, home
):
    edit_head(home, rich.a_name, "consolidated: false", "consolidated: maybe")
    mutate_db(
        home,
        lambda conn: (
            conn.execute("DROP TRIGGER memories_no_update"),
            conn.execute(
                "UPDATE memories SET merged_into = ? WHERE id = ?", (allocate(conn), rich.m1)
            ),
            conn.execute(
                "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, ?, '[]')",
                (first_event(conn), allocate(conn)),
            ),
            conn.execute(
                "INSERT INTO memories (id, title, isolated) VALUES (?, 'Lost', 0)",
                (allocate(conn),),
            ),
        ),
    )

    # sem o conjunto de `head`s, `broken_merge` (destino), `orphan_trigger` e `lost_chain` calam
    assert_only(home, "head_malformed", rich.a_name)


def test_a_malformed_head_does_not_stop_the_checks_of_the_other_heads(rich, home):
    edit_head(home, rich.a_name, "consolidated: false", "consolidated: maybe")
    edit_head(home, rich.b_name, f"collides_with: {rich.a}", "collides_with: 999999")

    codes = [problem.code for problem in check(home)]

    assert codes == ["head_malformed", "collides_with_missing"]


def test_leftover_temp_file_is_reported(rich, home):
    (heads_dir(home) / "ana-lives-in-santos.md.tmp").write_bytes(b"half a file")

    assert_only(home, "leftover_temp_file", "ana-lives-in-santos.md.tmp")


def test_head_duplicate_id_is_reported_once_with_both_names(rich, home):
    twin = f"ana-lives-in-santos ({rich.a}).md"
    shutil.copy(heads_dir(home) / rich.a_name, heads_dir(home) / twin)

    assert_only(home, "head_duplicate_id", f"head id {rich.a}", rich.a_name, twin, "2 files")


def test_head_in_depths_reports_an_md_whose_id_is_already_in_memories(rich, home):
    restore_head_file(home, rich.i1, "Isolated Memory")

    assert_only(home, "head_in_depths", "isolated-memory.md", f"head {rich.i1}")


def test_broken_previous_reports_a_head_whose_previous_is_another_head(rich, home):
    edit_head(
        home,
        rich.b_name,
        "title: Ana Lives In Santos\n",
        f"title: Ana Lives In Santos\nprevious: {rich.a}\nlinked_by: ingestion\n",
    )

    assert_only(home, "broken_previous", rich.b_name, f"previous {rich.a}")


def test_broken_previous_reports_a_head_whose_previous_does_not_exist(rich, home):
    edit_head(
        home,
        rich.b_name,
        "title: Ana Lives In Santos\n",
        "title: Ana Lives In Santos\nprevious: 999999\nlinked_by: read\n",
    )

    assert_only(home, "broken_previous", rich.b_name, "previous 999999")


def test_broken_previous_reports_a_memories_row_that_points_to_nothing(rich, home):
    def action(conn):
        conn.execute(
            "INSERT INTO memories (id, title, previous_id, isolated, merged_into, linked_by) "
            "VALUES (?, 'Dangling', 999999, 0, NULL, 'ingestion')",
            (allocate(conn),),
        )

    mutate_db(home, action, foreign_keys=False)

    codes = [problem.code for problem in check(home)]

    # a chave estrangeira já o acusa (`sqlite_integrity`) e a linha não tem sucessor (`lost_chain`)
    assert codes == ["sqlite_integrity", "broken_previous", "lost_chain"]
    assert "previous_id 999999" in check(home)[1].detail


def test_previous_cycle_reports_a_loop_between_two_memories(rich, home):
    ids = []

    def action(conn):
        first, second = allocate(conn), allocate(conn)
        ids.extend((first, second))
        for memory_id, previous_id in ((first, second), (second, first)):
            conn.execute(
                "INSERT INTO memories (id, title, previous_id, isolated, merged_into, linked_by) "
                "VALUES (?, 'Loop', ?, 0, NULL, 'ingestion')",
                (memory_id, previous_id),
            )

    mutate_db(home, action, foreign_keys=False)

    problems = assert_only(home, "previous_cycle")

    assert problems[0].detail == f"the previous chain loops through memory ids {ids}"


def test_previous_cycle_reports_a_memory_that_is_its_own_previous(rich, home):
    ids = []

    def action(conn):
        memory_id = allocate(conn)
        ids.append(memory_id)
        conn.execute(
            "INSERT INTO memories (id, title, previous_id, isolated, merged_into, linked_by) "
            "VALUES (?, 'Loop', ?, 0, NULL, 'ingestion')",
            (memory_id, memory_id),
        )

    mutate_db(home, action)

    problems = assert_only(home, "previous_cycle")

    assert problems[0].detail == f"the previous chain loops through memory ids {ids}"


def test_previous_cycle_is_reported_once_and_only_with_the_ids_of_the_loop(rich, home):
    ids = []

    def action(conn):
        entry, first, second = allocate(conn), allocate(conn), allocate(conn)
        ids.extend((entry, first, second))
        for memory_id, previous_id in ((first, second), (second, first), (entry, first)):
            conn.execute(
                "INSERT INTO memories (id, title, previous_id, isolated, merged_into, linked_by) "
                "VALUES (?, 'Loop', ?, 0, NULL, 'ingestion')",
                (memory_id, previous_id),
            )
        conn.execute(  # `entry` precisa ser apontado, ou seria `lost_chain`
            "INSERT INTO memories (id, title, previous_id, isolated, merged_into, linked_by) "
            "VALUES (?, 'Tail', ?, 0, NULL, 'ingestion')",
            (allocate(conn), entry),
        )

    mutate_db(home, action, foreign_keys=False)

    problems = check(home)

    _, first, second = ids
    assert [problem.code for problem in problems] == ["previous_cycle", "lost_chain"]
    assert problems[0].detail == f"the previous chain loops through memory ids {[first, second]}"


def test_lost_chain_reports_a_superseded_memory_that_nobody_points_to(rich, home):
    memory_id = None

    def action(conn):
        nonlocal memory_id
        memory_id = allocate(conn)
        conn.execute(
            "INSERT INTO memories (id, title, isolated) VALUES (?, 'Lost', 0)", (memory_id,)
        )

    mutate_db(home, action)

    assert_only(home, "lost_chain", f"memory {memory_id}")


def test_lost_chain_reports_the_predecessor_of_a_successor_that_lost_its_previous(rich, home):
    drop_lines(home, "chain-new.md", "previous: ", "linked_by: ")

    assert_only(home, "lost_chain", f"memory {rich.c2}")


def test_lost_chain_does_not_report_isolated_nor_merged_memories(rich, home):
    # `i1` (isolated) e `m1` (merged) não têm sucessor com `previous`, e não são perdidos
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        rows = conn.execute("SELECT id FROM memories WHERE isolated = 1 OR merged_into IS NOT NULL")
        assert {row[0] for row in rows} == {rich.i1, rich.m1}

    assert check(home) == []


def test_broken_merge_reports_a_destination_that_is_neither_a_head_nor_in_memories(rich, home):
    def action(conn):
        conn.execute("DROP TRIGGER memories_no_update")
        conn.execute("UPDATE memories SET merged_into = ? WHERE id = ?", (allocate(conn), rich.m1))

    mutate_db(home, action)

    assert_only(home, "broken_merge", f"memory {rich.m1}", "neither a head file nor in memories")


def test_broken_merge_reports_a_trigger_that_is_missing_at_the_destination(rich, home):
    def action(conn):
        event_id = conn.execute(
            "INSERT INTO events (text, received_at) VALUES ('sentinel extra', ?)", (RECEIVED_AT,)
        ).lastrowid
        conn.execute(
            "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, ?, '[\"x\"]')",
            (event_id, rich.m1),
        )

    mutate_db(home, action)

    assert_only(home, "broken_merge", f"memory {rich.m1}", f"merged into {rich.d1}", "missing")


def test_broken_merge_reports_a_trigger_whose_excerpts_differ_at_the_destination(rich, home):
    def action(conn):
        conn.execute("DROP TRIGGER triggers_no_update")
        conn.execute(
            "UPDATE triggers SET excerpts = '[\"different\"]' WHERE memory_id = ?", (rich.m1,)
        )

    mutate_db(home, action)

    assert_only(home, "broken_merge", f"memory {rich.m1}", "different")


def test_head_without_trigger_reports_a_head_that_has_no_trigger(rich, home):
    def action(conn):
        conn.execute("DROP TRIGGER triggers_no_delete")
        conn.execute("DELETE FROM triggers WHERE memory_id = ?", (rich.a,))

    mutate_db(home, action)

    assert_only(home, "head_without_trigger", rich.a_name, f"head {rich.a}")


def test_head_events_mismatch_reports_events_that_differ_from_the_triggers(rich, home):
    text = read_text(home, rich.a_name)
    line = next(line for line in text.splitlines() if line.startswith("events: "))
    edit_head(home, rich.a_name, line, "events: [999999]")

    assert_only(home, "head_events_mismatch", rich.a_name, "[999999]")


def test_head_events_mismatch_reports_a_body_that_differs_from_the_regeneration(rich, home):
    edit_head(home, rich.a_name, "- sentinel excerpt a\n", "- sentinel excerpt changed\n")

    problems = assert_only(home, "head_events_mismatch", rich.a_name, "body")

    assert "regenerated" in problems[0].detail


def test_head_events_mismatch_reports_a_body_that_differs_only_by_surrounding_whitespace(
    rich, home
):
    text = read_text(home, rich.a_name)
    write_text(home, rich.a_name, text + "\n")  # uma linha vazia a mais no fim do corpo

    assert_only(home, "head_events_mismatch", rich.a_name, "body")


def test_head_events_mismatch_is_one_problem_per_file_even_when_events_and_body_differ(rich, home):
    text = read_text(home, rich.a_name)
    line = next(line for line in text.splitlines() if line.startswith("events: "))
    edit_head(home, rich.a_name, line, "events: [999999]")
    edit_head(home, rich.a_name, "- sentinel excerpt a\n", "- sentinel excerpt changed\n")

    problems = assert_only(home, "head_events_mismatch", rich.a_name, "[999999]")

    assert "body" not in problems[0].detail


def test_head_events_mismatch_reports_an_empty_body_when_the_triggers_cannot_be_regenerated(
    rich, home
):
    def action(conn):
        conn.execute("DROP TRIGGER triggers_no_update")
        conn.execute("UPDATE triggers SET excerpts = ? WHERE memory_id = ?", ('["a\\rb"]', rich.a))

    mutate_db(home, action)
    text = read_text(home, rich.a_name)
    write_text(home, rich.a_name, text[: text.index("## Event")])  # corpo vazio

    assert_only(home, "head_events_mismatch", rich.a_name, "body")


def test_head_events_mismatch_reports_a_body_that_cannot_be_regenerated(rich, home):
    def action(conn):  # um `excerpt` com `\r` não cabe no formato do `head`
        conn.execute("DROP TRIGGER triggers_no_update")
        conn.execute("UPDATE triggers SET excerpts = ? WHERE memory_id = ?", ('["a\\rb"]', rich.a))

    mutate_db(home, action)

    assert_only(home, "head_events_mismatch", rich.a_name, "body")


def test_head_events_mismatch_reports_a_body_when_an_excerpt_is_not_text(rich, home):
    def action(conn):
        conn.execute("DROP TRIGGER triggers_no_update")
        conn.execute("UPDATE triggers SET excerpts = '[1]' WHERE memory_id = ?", (rich.a,))

    mutate_db(home, action)

    assert_only(home, "head_events_mismatch", rich.a_name, "body")


def test_head_events_mismatch_reports_a_body_when_the_excerpts_are_not_json(rich, home):
    def action(conn):
        conn.execute("DROP TRIGGER triggers_no_update")
        conn.execute("UPDATE triggers SET excerpts = 'not json' WHERE memory_id = ?", (rich.a,))

    mutate_db(home, action, ignore_check=True)

    codes = [problem.code for problem in check(home)]

    # (o `integrity_check` de uma conexão `mode=ro` não confere os CHECK do esquema, `*M1.6:*`)
    assert "head_events_mismatch" in codes
    assert set(codes) <= {"sqlite_integrity", "head_events_mismatch"}


def test_head_events_mismatch_reports_a_body_when_the_excerpts_are_not_a_list(rich, home):
    def action(conn):
        conn.execute("DROP TRIGGER triggers_no_update")
        conn.execute("UPDATE triggers SET excerpts = '5' WHERE memory_id = ?", (rich.a,))

    mutate_db(home, action, ignore_check=True)

    codes = [problem.code for problem in check(home)]

    assert "head_events_mismatch" in codes
    assert set(codes) <= {"sqlite_integrity", "head_events_mismatch"}


def test_orphan_trigger_reports_a_trigger_of_a_memory_that_is_neither_a_head_nor_in_memories(
    rich, home
):
    memory_id = None

    def action(conn):
        nonlocal memory_id
        memory_id = allocate(conn)
        conn.execute(
            "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, ?, '[\"t\"]')",
            (first_event(conn), memory_id),
        )

    mutate_db(home, action)

    assert_only(home, "orphan_trigger", f"memory {memory_id}")


def test_orphan_trigger_is_reported_for_a_head_whose_file_was_deleted(rich, home):
    (heads_dir(home) / "merge-target.md").unlink()

    codes = [problem.code for problem in check(home)]

    # o destino do `merge` some junto: os `trigger`s dele e os que `m1` copiou ficam sem `head`
    assert codes == ["broken_merge", "orphan_trigger"]


def test_collides_with_missing_reports_a_collides_with_that_was_never_allocated(rich, home):
    edit_head(home, rich.b_name, f"collides_with: {rich.a}", "collides_with: 999999")

    assert_only(home, "collides_with_missing", rich.b_name, "collides_with 999999")


def test_pending_create_reports_a_creation_that_the_recovery_has_not_finished(home):
    store = Store.open(Layout(home))
    with pytest.raises(Crash):
        make_head_with_hook(store, "Fresh Head", "after_step_2")
    store.close()

    assert_only(home, "pending_create", "memory 1", "recovery is pending")


def test_pending_exit_reports_an_exit_that_the_recovery_has_not_finished(home):
    store = Store.open(Layout(home))
    old = make_head(store, "Fresh Old")
    new = make_head(store, "Fresh New")
    with pytest.raises(Crash):
        store.exit_surface(
            old,
            kind="superseded",
            successor=new,
            linked_by="ingestion",
            hook=crash_at("after_step_3"),
        )
    store.close()

    assert_only(home, "pending_exit", f"memory {old}", "superseded", "recovery is pending")


def make_head_with_hook(store: Store, title: str, point: str) -> int:
    return store.create_head(
        title, triggers=[Trigger(new_event(store), ("sentinel excerpt",))], hook=crash_at(point)
    )


# ---------------------------------------------------------------------- queda e recovery


CREATE_POINTS = (
    ("before_commit", None),
    ("after_step_1", "pending_create"),
    ("after_tmp", "pending_create"),
    ("after_link", "pending_create"),
    ("after_step_2", "pending_create"),
    ("after_step_3", None),
)
EXIT_POINTS = (
    ("before_commit", None),
    ("after_step_1", "pending_exit"),
    ("after_tmp", "pending_exit"),
    ("after_step_2", "pending_exit"),
    ("after_step_3", "pending_exit"),
    ("after_step_4", None),
)


def crash_cases():
    for point, pending in CREATE_POINTS:
        yield pytest.param("create", point, pending, id=f"create-{point}")
    for kind in ("superseded", "isolated", "merged"):
        for point, pending in EXIT_POINTS:
            if kind == "isolated" and point == "after_tmp":
                continue  # `isolated` não tem passo 2: não existe o ponto `after_tmp`
            yield pytest.param(kind, point, pending, id=f"{kind}-{point}")


@pytest.mark.parametrize(("operation", "point", "pending"), list(crash_cases()))
def test_check_reports_the_pending_row_after_a_crash_and_nothing_after_the_recovery(
    operation, point, pending, home
):
    layout = Layout(home)
    store = Store.open(layout)
    old = make_head(store, "Fresh Old")
    new = make_head(store, "Fresh New")
    assert check(home) == []
    with pytest.raises(Crash):
        if operation == "create":
            make_head_with_hook(store, "Fresh Head", point)
        else:
            successor = None if operation == "isolated" else new
            linked_by = None if operation == "isolated" else "read"
            store.exit_surface(
                old, kind=operation, successor=successor, linked_by=linked_by, hook=crash_at(point)
            )
    store.close()

    problems = check(home)

    assert_no_leak(problems)
    if pending is None:  # a queda não deixou nada a refazer: o estado já é um estado final
        assert problems == []
    else:
        assert pending in [problem.code for problem in problems]
        if point == "after_tmp":
            assert "leftover_temp_file" in [problem.code for problem in problems]
        with Store.open(layout) as recovered:
            assert not recovered.recovery_report.did_nothing
    assert check(home) == []


# ---------------------------------------------------------------------- ordem


def test_problems_are_ordered_by_the_codes_of_the_spec_and_then_by_file_and_id(rich, home):
    (heads_dir(home) / "z-left.md.tmp").write_bytes(b"")
    (heads_dir(home) / "a-left.md.tmp").write_bytes(b"")
    edit_head(home, rich.b_name, f"collides_with: {rich.a}", "collides_with: 999999")
    drop_lines(home, "chain-new.md", "previous: ", "linked_by: ")
    (home / "memory.db-journal").write_bytes(b"x")

    problems = check(home)

    codes = [problem.code for problem in problems]
    assert codes == sorted(codes, key=CODES.index)
    assert codes == ["hot_journal", "leftover_temp_file", "leftover_temp_file"]
    assert [problem.detail.split(":")[0] for problem in problems[1:]] == [
        "a-left.md.tmp",
        "z-left.md.tmp",
    ]


def test_problems_are_ordered_by_the_codes_of_the_spec(rich, home):
    (heads_dir(home) / "left.md.tmp").write_bytes(b"")
    edit_head(home, rich.b_name, f"collides_with: {rich.a}", "collides_with: 999999")
    drop_lines(home, "chain-new.md", "previous: ", "linked_by: ")
    (heads_dir(home) / "notes.txt").write_bytes(b"x")

    codes = [problem.code for problem in check(home)]

    assert codes == [
        "head_malformed",
        "leftover_temp_file",
        "lost_chain",
        "collides_with_missing",
    ]


def test_the_same_state_always_gives_the_same_list(rich, home):
    (heads_dir(home) / "left.md.tmp").write_bytes(b"")
    edit_head(home, rich.b_name, f"collides_with: {rich.a}", "collides_with: 999999")

    assert check(home) == check(home)


def test_problem_is_part_of_the_public_api_of_the_storage_package():
    from llm_memory import storage

    assert storage.Problem is Problem
    assert "Problem" in storage.__all__


def test_problem_is_immutable(rich):
    problem = Problem("pending_create", "memory 1")

    with pytest.raises(AttributeError):
        problem.code = "pending_exit"  # type: ignore[misc]


def test_the_codes_are_the_seventeen_of_the_spec_in_the_order_of_the_table():
    assert CODES == (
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


def test_problems_of_the_same_code_follow_the_head_id_and_not_the_file_name(rich, home):
    # o nome `... (2).md` (id 2) vem antes de `....md` (id 1) na ordem alfabética
    assert rich.b_name < rich.a_name
    for name in (rich.a_name, rich.b_name):
        edit_head(
            home,
            name,
            "title: Ana Lives In Santos\n",
            "title: Ana Lives In Santos\nprevious: 999999\nlinked_by: read\n",
        )

    problems = check(home)

    assert [problem.code for problem in problems] == ["broken_previous", "broken_previous"]
    assert [problem.detail.split(":")[0] for problem in problems] == [rich.a_name, rich.b_name]


def test_the_order_does_not_depend_on_the_order_in_which_the_folder_is_listed(
    rich, home, monkeypatch
):
    for name in ("z.md.tmp", "m.md.tmp", "a.md.tmp"):
        (heads_dir(home) / name).write_bytes(b"")
    expected = check(home)
    real_scandir = os.scandir

    class Reversed:
        def __init__(self, path):
            self.entries = real_scandir(path)

        def __enter__(self):
            listing = list(self.entries.__enter__())
            return reversed(listing)

        def __exit__(self, *exc):
            return self.entries.__exit__(*exc)

    monkeypatch.setattr(os, "scandir", Reversed)

    assert check(home) == expected
    assert [problem.detail.split(":")[0] for problem in expected] == [
        "a.md.tmp",
        "m.md.tmp",
        "z.md.tmp",
    ]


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


def test_a_merge_destination_that_left_the_surface_is_not_a_broken_merge(rich, home):
    with Store.open(Layout(home)) as store:
        newer = make_head(store, "Fresh Head")
        store.exit_surface(rich.d1, kind="superseded", successor=newer, linked_by="read")

    assert check(home) == []


# ---------------------------------------------------------------------- só leitura


def corrupt_a_lot(home: Path, rich: Rich) -> None:
    (heads_dir(home) / "left.md.tmp").write_bytes(b"half")
    (heads_dir(home) / "notes.txt").write_bytes(b"x")
    edit_head(home, rich.b_name, f"collides_with: {rich.a}", "collides_with: 999999")
    restore_head_file(home, rich.i1, "Isolated Memory")
    mutate_db(
        home,
        lambda conn: conn.execute(
            "INSERT INTO pending_creates (memory_id, title) VALUES (?, 'x')", (rich.a,)
        ),
    )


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

    assert problems[0].code == "hot_journal"
    assert tree(home) == before


def test_check_hashes_of_the_database_and_of_every_md_are_equal_before_and_after(rich, home):
    corrupt_a_lot(home, rich)
    watched = [home / "memory.db", *sorted(heads_dir(home).glob("*.md"))]
    before = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in watched}

    check(home)

    assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in watched} == before
    assert len(watched) == 1 + 5  # banco, 4 `.md` do estado rico e o `.md` restaurado


def test_check_does_not_create_a_missing_heads_folder(rich, home):
    shutil.rmtree(heads_dir(home))

    check(home)

    assert not heads_dir(home).exists()


def test_check_works_on_files_marked_read_only(rich, home):
    paths = [home / "memory.db", *heads_dir(home).glob("*.md")]
    for path in paths:
        path.chmod(stat.S_IREAD)
    try:
        assert check(home) == []
    finally:
        for path in paths:
            path.chmod(stat.S_IREAD | stat.S_IWRITE)


def test_check_leaves_only_the_database_and_the_heads_folder_in_the_data_folder(rich, home):
    # um banco `mode=ro` nunca cria `-journal`; conferido pela lista de arquivos depois do `check`
    check(home)

    assert not (home / "memory.db-journal").exists()
    assert sorted(path.name for path in home.iterdir()) == ["heads", "memory.db"]


def test_no_detail_ever_carries_a_title_an_event_or_an_excerpt(rich, home):
    corrupt_a_lot(home, rich)
    edit_head(home, rich.a_name, "- sentinel excerpt a\n", "- changed\n")
    shutil.copy(
        heads_dir(home) / rich.a_name, heads_dir(home) / f"ana-lives-in-santos ({rich.a}).md"
    )

    problems = check(home)

    assert len(problems) >= 6
    assert_no_leak(problems)
