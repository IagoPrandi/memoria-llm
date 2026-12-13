import dataclasses
import os
import sys
import time
import unicodedata

import pytest

from llm_memory.storage import (
    Database,
    Head,
    HeadEntry,
    HeadIndex,
    HeadStore,
    Layout,
    StorageError,
    Store,
    Trigger,
)
from llm_memory.storage import heads as heads_module
from llm_memory.storage.filenames import file_name, file_name_with_id
from llm_memory.storage.head_format import parse_bytes, render, render_body

SENTINEL = "sentinel-text-must-not-appear-in-errors"
TITLE = "Ana lives in Santos."
NAME = "ana-lives-in-santos..md"

windows_only = pytest.mark.skipif(
    sys.platform != "win32",
    reason="o Windows recusa trocar ou apagar um arquivo aberto (achado 12)",
)


class InjectedFailure(Exception):
    """Falha injetada pelo teste (nunca é uma exceção do SQLite nem do sistema de arquivos)."""


@pytest.fixture
def layout(tmp_path):
    return Layout(tmp_path / "dados")


@pytest.fixture
def store(layout):
    with Store.open(layout) as opened:
        yield opened


@pytest.fixture
def heads_dir(store, layout):
    return layout.heads_dir


def new_event(store: Store, text: str = "e") -> int:
    return store.add_event(text, None, None, "2026-12-13T00:00:00Z")


def make_head(
    store: Store,
    title: str = TITLE,
    *,
    events: int = 1,
    excerpts: tuple[str, ...] = ("x",),
    collides_with: int | None = None,
    hook=None,
) -> int:
    triggers = [Trigger(new_event(store), excerpts) for _ in range(events)]
    return store.create_head(title, triggers=triggers, collides_with=collides_with, hook=hook)


def count(store: Store, table: str) -> int:
    return store.db.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def database_counts(store: Store) -> dict[str, int]:
    tables = ("memory_ids", "triggers", "pending_creates", "memories", "pending_exits")
    return {table: count(store, table) for table in tables}


def names(heads_dir) -> list[str]:
    return sorted(path.name for path in heads_dir.iterdir())


def name_of(store: Store, memory_id: int) -> str:
    return store.index.get(memory_id).name


def raise_injected(name: str) -> None:
    raise InjectedFailure(name)


# ---------------------------------------------------------------- create_head: o nome


def test_create_head_with_a_free_name_publishes_the_natural_name_and_returns_the_id(
    store, heads_dir
):
    memory_id = make_head(store)

    assert memory_id == 1
    assert names(heads_dir) == [NAME]
    assert name_of(store, memory_id) == NAME


def test_create_head_returns_increasing_ids_for_different_titles(store, heads_dir):
    first = make_head(store, "One")
    second = make_head(store, "Two")

    assert (first, second) == (1, 2)
    assert names(heads_dir) == ["one.md", "two.md"]


def test_create_head_normalizes_the_title_to_nfc_before_writing_anything(store, heads_dir):
    composed = "Caf" + chr(0xE9)
    decomposed = unicodedata.normalize("NFD", composed)
    assert decomposed != composed

    memory_id = make_head(store, decomposed)

    assert store.read_head(memory_id).title == composed
    assert names(heads_dir) == [file_name(composed)]


def test_create_head_with_the_same_name_in_another_case_gets_the_id_suffix_and_keeps_the_first(
    store, heads_dir
):
    first = make_head(store, "Ana lives in Santos")
    first_bytes = (heads_dir / "ana-lives-in-santos.md").read_bytes()

    second = make_head(store, "ANA LIVES IN SANTOS")

    assert names(heads_dir) == ["ana-lives-in-santos (2).md", "ana-lives-in-santos.md"]
    assert (heads_dir / "ana-lives-in-santos.md").read_bytes() == first_bytes
    assert name_of(store, first) == "ana-lives-in-santos.md"
    assert name_of(store, second) == file_name_with_id("ANA LIVES IN SANTOS", second)
    assert store.read_head(second).title == "ANA LIVES IN SANTOS"


@windows_only
def test_create_head_does_not_overwrite_a_file_whose_name_differs_only_in_case(store, heads_dir):
    foreign = heads_dir / "Ana-Lives-In-Santos..md"  # a caixa do nome é a que o criador usou
    foreign_head = Head(50, "Foreign", None, None, None, (9,), False)
    foreign.write_bytes(render(foreign_head, [Trigger(9, ("x",))]).encode("utf-8"))
    foreign_bytes = foreign.read_bytes()

    memory_id = make_head(store)

    assert foreign.read_bytes() == foreign_bytes
    assert names(heads_dir) == ["Ana-Lives-In-Santos..md", "ana-lives-in-santos. (1).md"]
    assert name_of(store, memory_id) == "ana-lives-in-santos. (1).md"


def test_create_head_uses_the_id_suffix_when_the_cut_stem_collides(store, heads_dir):
    long_stem = "a" * 100
    first = make_head(store, long_stem + "x")
    second = make_head(store, long_stem + "y")

    assert name_of(store, first) == long_stem + ".md"
    assert name_of(store, second) == f"{long_stem} ({second}).md"
    assert store.read_head(first).title == long_stem + "x"
    assert store.read_head(second).title == long_stem + "y"


def test_create_head_fails_with_a_real_error_when_the_suffixed_name_also_exists(store, heads_dir):
    (heads_dir / "t.md").write_bytes(b"foreign one")
    (heads_dir / "t (1).md").write_bytes(b"foreign two")
    event_id = new_event(store)

    with pytest.raises(StorageError, match="already exists"):
        store.create_head("t", triggers=[Trigger(event_id, ("x",))])

    assert (heads_dir / "t.md").read_bytes() == b"foreign one"
    assert (heads_dir / "t (1).md").read_bytes() == b"foreign two"
    # a intenção continua gravada: o recovery (M1.5) é quem retoma
    assert [pending.memory_id for pending in store.db.pending_creates()] == [1]


def test_a_publish_error_other_than_an_existing_name_is_a_storage_error_without_the_suffix(
    store, heads_dir, monkeypatch
):
    calls = []

    def refuse(source, target):
        calls.append(target)
        raise PermissionError(13, "access denied")

    monkeypatch.setattr(os, "link", refuse)
    event_id = new_event(store)

    with pytest.raises(StorageError, match="cannot publish the file: access denied"):
        store.create_head(TITLE, triggers=[Trigger(event_id, ("x",))])

    assert len(calls) == 1
    assert [path.name for path in heads_dir.iterdir()] == [NAME + ".tmp"]


# ---------------------------------------------------------------- create_head: o conteúdo


def test_the_created_file_has_the_events_and_body_regenerated_from_the_stored_triggers(
    store, heads_dir
):
    first, second = new_event(store), new_event(store)
    memory_id = store.create_head(
        TITLE,
        triggers=[
            Trigger(first, ("Ana was tired of the city", "decided to move")),
            Trigger(second, ("line one\nline two",)),
        ],
    )

    data = (heads_dir / NAME).read_bytes()
    head, body = parse_bytes(data, NAME)
    stored = store.db.triggers_of(memory_id)

    assert head.events == (first, second)
    assert body == render_body(stored)
    assert body == (
        f"## Event {first}\n- Ana was tired of the city\n- decided to move\n"
        f"## Event {second}\n- line one\n  line two\n"
    )
    assert data == render(head, stored).encode("utf-8")


def test_the_created_file_is_generated_from_sqlite_and_not_from_the_argument(store, heads_dir):
    first, second = new_event(store), new_event(store)

    memory_id = store.create_head(
        TITLE, triggers=[Trigger(second, ("later",)), Trigger(first, ("earlier",))]
    )

    head, body = parse_bytes((heads_dir / NAME).read_bytes(), NAME)
    assert head.events == (first, second)  # a ordem de triggers_of, não a do argumento
    assert body == render_body(store.db.triggers_of(memory_id))


def test_the_created_file_is_utf8_with_newline_endings_and_no_carriage_return(store, heads_dir):
    make_head(store, "Caf" + chr(0xE9) + " in Sao Paulo", excerpts=("a" + chr(0xE7) + "ao", "b"))

    data = (heads_dir / file_name("Caf" + chr(0xE9) + " in Sao Paulo")).read_bytes()

    assert b"\r" not in data
    assert data.endswith(b"\n")
    assert not data.startswith(b"\xef\xbb\xbf")
    assert ("a" + chr(0xE7) + "ao") in data.decode("utf-8")


def test_the_created_file_is_not_consolidated_and_has_no_previous(store):
    memory_id = make_head(store)

    head = store.read_head(memory_id)

    assert (head.previous, head.linked_by, head.consolidated) == (None, None, False)
    assert head.id == memory_id
    assert head.title == TITLE
    assert head.collides_with is None


def test_create_head_records_collides_with_in_the_file_and_in_the_intent_row(store):
    first = make_head(store)
    seen = []

    def watch(name):
        if name == "after_step_1":
            seen.extend(store.db.pending_creates())

    second = make_head(store, TITLE, collides_with=first, hook=watch)

    assert store.read_head(second).collides_with == first
    assert [(row.memory_id, row.title, row.collides_with) for row in seen] == [
        (second, TITLE, first)
    ]


def test_create_head_stores_the_triggers_in_sqlite(store):
    first, second = new_event(store), new_event(store)

    memory_id = store.create_head(
        TITLE, triggers=[Trigger(first, ("a",)), Trigger(second, ("b", "c"))]
    )

    assert store.db.triggers_of(memory_id) == [Trigger(first, ("a",)), Trigger(second, ("b", "c"))]


# ---------------------------------------------------------------- create_head: os passos


def test_pending_creates_is_empty_and_no_temp_file_is_left_at_the_end(store, heads_dir):
    make_head(store)
    make_head(store, "Another title")

    assert store.db.pending_creates() == []
    assert not [name for name in names(heads_dir) if name.endswith(".tmp")]


def test_create_head_runs_the_three_steps_calling_the_hook_points_in_order(store, heads_dir):
    snapshots = []

    def record(name):
        snapshots.append(
            (
                name,
                names(heads_dir),
                [pending.memory_id for pending in store.db.pending_creates()],
                count(store, "triggers"),
            )
        )

    memory_id = make_head(store, hook=record)

    assert memory_id == 1
    assert snapshots == [
        ("before_commit", [], [1], 1),  # dentro da transação: ainda nenhum arquivo
        ("after_step_1", [], [1], 1),
        ("after_tmp", [NAME + ".tmp"], [1], 1),
        ("after_link", [NAME, NAME + ".tmp"], [1], 1),
        ("after_step_2", [NAME], [1], 1),
        ("after_step_3", [NAME], [], 1),
    ]


def test_a_failure_in_before_commit_leaves_no_id_no_trigger_no_pending_and_no_file(
    store, heads_dir
):
    event_id = new_event(store)

    with pytest.raises(InjectedFailure):
        store.create_head(TITLE, triggers=[Trigger(event_id, ("x",))], hook=raise_injected)

    assert database_counts(store) == dict.fromkeys(database_counts(store), 0)
    assert names(heads_dir) == []


def test_create_head_writes_the_temp_file_with_flush_before_fsync(store, heads_dir, monkeypatch):
    sizes = []
    real_fsync = os.fsync

    def spy(descriptor):
        sizes.append([path.stat().st_size for path in heads_dir.glob("*.tmp")])
        real_fsync(descriptor)

    monkeypatch.setattr(os, "fsync", spy)

    make_head(store)

    expected = (heads_dir / NAME).stat().st_size
    assert sizes == [[expected]]  # um fsync, com o conteúdo inteiro já enviado ao sistema


def test_a_stale_temp_file_does_not_block_create_head(store, heads_dir):
    (heads_dir / (NAME + ".tmp")).write_bytes(b"leftover of an earlier crash")

    memory_id = make_head(store)

    assert names(heads_dir) == [NAME]
    assert store.read_head(memory_id).title == TITLE


def test_a_failure_deleting_the_temp_file_is_a_storage_error_and_leaves_pending(
    store, heads_dir, monkeypatch
):
    def refuse(target):
        raise PermissionError(13, "access denied")

    monkeypatch.setattr(os, "unlink", refuse)
    event_id = new_event(store)

    with pytest.raises(StorageError, match="cannot delete the temporary file: access denied"):
        store.create_head(TITLE, triggers=[Trigger(event_id, ("x",))])

    # o `.md` já estava publicado; o `recovery` apaga o `.tmp` e a linha de intenção
    assert names(heads_dir) == [NAME, NAME + ".tmp"]
    assert [pending.memory_id for pending in store.db.pending_creates()] == [1]


def test_a_failure_while_writing_the_temp_file_is_a_storage_error_and_leaves_pending(
    store, heads_dir, monkeypatch
):
    def refuse(descriptor):
        raise OSError(5, "disk error")

    monkeypatch.setattr(os, "fsync", refuse)
    event_id = new_event(store)

    with pytest.raises(StorageError, match="cannot write the temporary file: disk error"):
        store.create_head(TITLE, triggers=[Trigger(event_id, ("x",))])

    assert [path.name for path in heads_dir.iterdir()] == [NAME + ".tmp"]
    assert [pending.memory_id for pending in store.db.pending_creates()] == [1]


# ---------------------------------------------------------------- create_head: recusas


@pytest.mark.parametrize("triggers", [[], ()])
def test_create_head_with_empty_triggers_is_refused_without_writing_anything(
    store, heads_dir, triggers
):
    with pytest.raises(StorageError, match="at least one trigger"):
        store.create_head(TITLE, triggers=triggers)

    assert database_counts(store) == dict.fromkeys(database_counts(store), 0)
    assert names(heads_dir) == []


def test_create_head_with_a_carriage_return_excerpt_is_refused_without_writing_anything(
    store, heads_dir
):
    good, bad = new_event(store), new_event(store)

    with pytest.raises(StorageError, match="carriage return") as raised:
        store.create_head(
            TITLE,
            triggers=[Trigger(good, ("fine",)), Trigger(bad, (f"{SENTINEL}\r\nmore",))],
        )

    assert SENTINEL not in str(raised.value)
    assert database_counts(store) == dict.fromkeys(database_counts(store), 0)
    assert names(heads_dir) == []


@pytest.mark.parametrize(
    "title", ["", "   ", "line\nbreak", "x" * 301, "a" + chr(0) + "b"], ids=repr
)
def test_create_head_with_an_invalid_title_is_refused_without_writing_anything(
    store, heads_dir, title
):
    event_id = new_event(store)

    with pytest.raises(StorageError):
        store.create_head(title, triggers=[Trigger(event_id, ("x",))])

    assert database_counts(store) == dict.fromkeys(database_counts(store), 0)
    assert names(heads_dir) == []


def test_create_head_with_an_unknown_event_leaves_nothing_behind(store, heads_dir):
    with pytest.raises(StorageError, match="FOREIGN KEY"):
        store.create_head(TITLE, triggers=[Trigger(999, ("x",))])

    assert database_counts(store) == dict.fromkeys(database_counts(store), 0)
    assert names(heads_dir) == []


# ---------------------------------------------------------------- replace_head


def test_replace_head_swaps_the_content_and_leaves_no_temp_file(store, heads_dir):
    memory_id = make_head(store)
    head = store.read_head(memory_id)

    store.replace_head(
        dataclasses.replace(head, previous=99, linked_by="ingestion", consolidated=True)
    )

    assert names(heads_dir) == [NAME]
    replaced = store.read_head(memory_id)
    assert (replaced.previous, replaced.linked_by, replaced.consolidated) == (99, "ingestion", True)
    assert replaced.title == TITLE
    assert replaced.id == memory_id


def test_replace_head_keeps_the_same_file_name_even_when_the_file_had_the_id_suffix(
    store, heads_dir
):
    make_head(store, "Ana lives in Santos")
    second = make_head(store, "ANA LIVES IN SANTOS")
    suffixed = name_of(store, second)

    store.replace_head(dataclasses.replace(store.read_head(second), consolidated=True))

    assert names(heads_dir) == [suffixed, "ana-lives-in-santos.md"]
    assert name_of(store, second) == suffixed
    assert store.read_head(second).consolidated is True


def test_replace_head_writes_bytes_without_carriage_returns_and_ends_with_a_newline(
    store, heads_dir
):
    memory_id = make_head(store)

    store.replace_head(dataclasses.replace(store.read_head(memory_id), consolidated=True))

    data = (heads_dir / NAME).read_bytes()
    assert b"\r" not in data
    assert data.endswith(b"\n")


def test_replace_head_regenerates_the_body_from_sqlite(store, heads_dir):
    memory_id = make_head(store, excerpts=("first excerpt",))
    head = store.read_head(memory_id)
    second = new_event(store)
    # INSERT em `triggers` é permitido; é o que o `merge` fará na M1.5 (D-E1-10)
    store.db.conn.execute(
        "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, ?, ?)",
        (second, memory_id, '["from the merged memory"]'),
    )

    store.replace_head(dataclasses.replace(head, events=(*head.events, second)))

    replaced, body = parse_bytes((heads_dir / NAME).read_bytes(), NAME)
    assert replaced.events == (*head.events, second)
    assert body == render_body(store.db.triggers_of(memory_id))
    assert "from the merged memory" in body
    assert store.index.get(memory_id).events == (*head.events, second)


def test_replace_head_refuses_events_that_differ_from_the_triggers_and_keeps_the_file(
    store, heads_dir
):
    memory_id = make_head(store)
    head = store.read_head(memory_id)
    before = (heads_dir / NAME).read_bytes()

    with pytest.raises(StorageError, match="do not match the trigger event ids"):
        store.replace_head(dataclasses.replace(head, events=(head.events[0], 98, 99)))

    assert (heads_dir / NAME).read_bytes() == before
    assert names(heads_dir) == [NAME]


def test_replace_head_refuses_a_title_change(store, heads_dir):
    memory_id = make_head(store)
    head = store.read_head(memory_id)
    before = (heads_dir / NAME).read_bytes()

    with pytest.raises(StorageError, match="title cannot change"):
        store.replace_head(dataclasses.replace(head, title="Another title"))

    assert (heads_dir / NAME).read_bytes() == before
    assert names(heads_dir) == [NAME]


def test_replace_head_refuses_an_id_without_a_file(store, heads_dir):
    memory_id = make_head(store)
    head = store.read_head(memory_id)

    with pytest.raises(StorageError, match="no head with id 77"):
        store.replace_head(dataclasses.replace(head, id=77))

    assert names(heads_dir) == [NAME]


def test_replace_head_refuses_when_the_file_is_gone_and_does_not_create_it(store, heads_dir):
    memory_id = make_head(store)
    head = store.read_head(memory_id)
    (heads_dir / NAME).unlink()

    with pytest.raises(StorageError, match="file to replace does not exist"):
        store.replace_head(dataclasses.replace(head, consolidated=True))

    assert names(heads_dir) == []


def test_a_failure_before_the_replace_keeps_the_old_file_intact(store, heads_dir):
    memory_id = make_head(store)
    head = store.read_head(memory_id)
    before = (heads_dir / NAME).read_bytes()

    with pytest.raises(InjectedFailure):
        store.replace_head(dataclasses.replace(head, consolidated=True), hook=raise_injected)

    assert (heads_dir / NAME).read_bytes() == before
    assert store.index.get(memory_id).consolidated is False
    # como numa queda: o `.tmp` fica, e o `recovery` o apaga
    assert names(heads_dir) == [NAME, NAME + ".tmp"]


def test_a_failure_while_writing_the_replacement_keeps_the_old_file_intact(
    store, heads_dir, monkeypatch
):
    memory_id = make_head(store)
    head = store.read_head(memory_id)
    before = (heads_dir / NAME).read_bytes()

    def refuse(descriptor):
        raise OSError(5, "disk error")

    monkeypatch.setattr(os, "fsync", refuse)
    with pytest.raises(StorageError, match="cannot write the temporary file"):
        store.replace_head(dataclasses.replace(head, consolidated=True))

    assert (heads_dir / NAME).read_bytes() == before


def test_replace_head_calls_after_tmp_with_the_temp_written_and_the_old_file_in_place(
    store, heads_dir
):
    memory_id = make_head(store)
    head = store.read_head(memory_id)
    before = (heads_dir / NAME).read_bytes()
    seen = []

    def record(name):
        seen.append((name, names(heads_dir), (heads_dir / NAME).read_bytes() == before))

    store.replace_head(dataclasses.replace(head, consolidated=True), hook=record)

    assert seen == [("after_tmp", [NAME, NAME + ".tmp"], True)]


def test_replace_head_writes_the_temp_file_with_flush_before_fsync(store, heads_dir, monkeypatch):
    memory_id = make_head(store)
    head = store.read_head(memory_id)
    sizes = []
    real_fsync = os.fsync

    def spy(descriptor):
        sizes.append([path.stat().st_size for path in heads_dir.glob("*.tmp")])
        real_fsync(descriptor)

    monkeypatch.setattr(os, "fsync", spy)

    store.replace_head(dataclasses.replace(head, consolidated=True))

    assert sizes == [[(heads_dir / NAME).stat().st_size]]


def test_replace_head_is_not_blocked_by_a_stale_temp_file(store, heads_dir):
    memory_id = make_head(store)
    (heads_dir / (NAME + ".tmp")).write_bytes(b"leftover")

    store.replace_head(dataclasses.replace(store.read_head(memory_id), consolidated=True))

    assert names(heads_dir) == [NAME]
    assert store.read_head(memory_id).consolidated is True


@windows_only
def test_an_open_file_blocks_the_replace_and_the_error_rises_without_a_retry(
    store, heads_dir, monkeypatch
):
    memory_id = make_head(store)
    head = store.read_head(memory_id)
    path = heads_dir / NAME
    before = path.read_bytes()
    calls = []
    real_replace = os.replace

    def spy(source, target):
        calls.append(target)
        return real_replace(source, target)

    monkeypatch.setattr(os, "replace", spy)

    with open(path, "rb"), pytest.raises(StorageError, match="cannot replace the file") as raised:
        store.replace_head(dataclasses.replace(head, consolidated=True))

    assert str(path) in str(raised.value)
    assert len(calls) == 1  # D-E1-7: nenhuma nova tentativa
    assert path.read_bytes() == before
    assert store.index.get(memory_id).consolidated is False
    # fechado o leitor, a troca passa
    store.replace_head(dataclasses.replace(head, consolidated=True))
    assert store.read_head(memory_id).consolidated is True
    assert names(heads_dir) == [NAME]


# ---------------------------------------------------------------- delete_head


def test_delete_head_removes_the_file(store, heads_dir):
    keep = make_head(store, "Keep me")
    gone = make_head(store)

    store.delete_head(gone)

    assert names(heads_dir) == ["keep-me.md"]
    assert gone not in store.index
    assert keep in store.index


def test_delete_head_of_an_absent_id_is_an_error(store, heads_dir):
    make_head(store)

    with pytest.raises(StorageError, match="no head with id 42"):
        store.delete_head(42)

    assert names(heads_dir) == [NAME]


def test_delete_head_twice_is_an_error_the_second_time(store):
    memory_id = make_head(store)
    store.delete_head(memory_id)

    with pytest.raises(StorageError, match="no head with id"):
        store.delete_head(memory_id)


def test_delete_head_of_a_file_removed_behind_the_back_is_an_error_and_keeps_the_index(
    store, heads_dir
):
    memory_id = make_head(store)
    assert memory_id in store.index
    (heads_dir / NAME).unlink()

    with pytest.raises(StorageError, match="cannot delete the file"):
        store.delete_head(memory_id)

    assert memory_id in store.index


@windows_only
def test_an_open_file_blocks_the_delete_and_the_error_rises_without_a_retry(
    store, heads_dir, monkeypatch
):
    memory_id = make_head(store)
    path = heads_dir / NAME
    calls = []
    real_unlink = os.unlink

    def spy(target):
        calls.append(target)
        return real_unlink(target)

    monkeypatch.setattr(os, "unlink", spy)

    with open(path, "rb"), pytest.raises(StorageError, match="cannot delete the file"):
        store.delete_head(memory_id)

    assert len(calls) == 1
    assert path.exists()
    assert memory_id in store.index


# ---------------------------------------------------------------- read_head e scan_heads


def test_read_head_returns_the_head_that_was_written(store):
    first, second = new_event(store), new_event(store)
    memory_id = store.create_head(
        TITLE, triggers=[Trigger(first, ("a",)), Trigger(second, ("b",))], collides_with=None
    )

    assert store.read_head(memory_id) == Head(
        id=memory_id,
        title=TITLE,
        previous=None,
        linked_by=None,
        collides_with=None,
        events=(first, second),
        consolidated=False,
    )


def test_read_head_of_an_absent_id_is_an_error(store):
    make_head(store)

    with pytest.raises(StorageError, match="no head with id 5"):
        store.read_head(5)


def test_read_head_refuses_a_file_that_has_another_id(store, heads_dir):
    first = make_head(store, "One")
    second = make_head(store, "Two")
    (heads_dir / name_of(store, first)).write_bytes(
        (heads_dir / name_of(store, second)).read_bytes()
    )

    with pytest.raises(StorageError, match=rf"has head id {second}, expected {first}"):
        store.read_head(first)


def test_read_head_is_strict_and_names_the_malformed_file(store, heads_dir):
    memory_id = make_head(store)
    assert memory_id in store.index  # o índice já existe: a análise é a do próprio read_head
    (heads_dir / NAME).write_bytes(b"not a head\n")

    with pytest.raises(StorageError, match="ana-lives-in-santos"):
        store.read_head(memory_id)


def test_scan_heads_ignores_temp_files_and_files_that_are_not_md(store, heads_dir):
    memory_id = make_head(store)
    (heads_dir / "other.md.tmp").write_bytes(b"garbage that is not a head")
    (heads_dir / (NAME + ".tmp")).write_bytes(b"more garbage")
    (heads_dir / "Thumbs.db").write_bytes(b"not a head either")

    scanned = store.scan_heads()

    assert [file.head.id for file in scanned] == [memory_id]
    assert [file.name for file in scanned] == [NAME]


def test_scan_heads_returns_the_name_the_head_and_the_body_in_id_order(store, heads_dir):
    ids = [make_head(store, "Zed"), make_head(store, "Amy"), make_head(store, "Bob")]

    scanned = store.scan_heads()

    assert [file.head.id for file in scanned] == sorted(ids)
    assert [file.name for file in scanned] == ["zed.md", "amy.md", "bob.md"]
    for file in scanned:
        assert file.body == render_body(store.db.triggers_of(file.head.id))


def test_scan_heads_refuses_a_malformed_file_naming_it(store, heads_dir):
    make_head(store)
    (heads_dir / "broken.md").write_bytes(b"---\nid: 1\n")

    with pytest.raises(StorageError, match="broken.md"):
        store.scan_heads()


def test_scan_heads_with_an_unreadable_md_entry_is_a_storage_error(tmp_path):
    folder = tmp_path / "heads"
    (folder / "folder-named-like-a-head.md").mkdir(parents=True)

    with pytest.raises(StorageError, match="cannot read the file"):
        heads_module.scan_directory(folder)


def test_scan_heads_of_a_missing_folder_is_an_error(tmp_path):
    with pytest.raises(StorageError, match="cannot list the heads folder"):
        heads_module.scan_directory(tmp_path / "missing")


def test_scan_heads_reads_every_md_file_without_needing_the_database(tmp_path):
    folder = tmp_path / "heads"
    folder.mkdir()
    head = Head(7, "Hand made", None, None, None, (3,), True)
    (folder / "hand-made.md").write_bytes(render(head, [Trigger(3, ("x",))]).encode("utf-8"))

    scanned = heads_module.scan_directory(folder)

    assert [(file.name, file.head) for file in scanned] == [("hand-made.md", head)]


def test_scan_heads_does_not_refuse_two_files_with_the_same_id(store, heads_dir):
    memory_id = make_head(store)
    (heads_dir / "copy.md").write_bytes((heads_dir / NAME).read_bytes())

    scanned = store.scan_heads()

    assert [(file.name, file.head.id) for file in scanned] == [
        (NAME, memory_id),
        ("copy.md", memory_id),
    ]


# ---------------------------------------------------------------- índice


def test_the_index_is_built_by_a_scan_the_first_time_it_is_used(layout):
    with Store.open(layout) as first:
        one, two = make_head(first, "One"), make_head(first, "Two")

    with Store.open(layout) as reopened:
        index = reopened.index

        assert len(index) == 2
        assert index.get(one) == HeadEntry(one, "One", "one.md", None, (1,), False)
        assert index.get(two).name == "two.md"


def test_the_index_is_built_once_and_not_scanned_again(store, heads_dir, monkeypatch):
    make_head(store)
    scans = []
    real_scan = heads_module.scan_directory

    def counting(folder):
        scans.append(folder)
        return real_scan(folder)

    monkeypatch.setattr(heads_module, "scan_directory", counting)

    first = store.index
    (heads_dir / "late.md").write_bytes(
        render(Head(50, "Late", None, None, None, (9,), False), [Trigger(9, ("x",))]).encode()
    )

    assert store.index is first
    assert 50 not in store.index  # em memória: não relê o disco
    assert len(scans) == 1


def test_scan_heads_does_not_touch_the_index(store, heads_dir):
    make_head(store)
    index = store.index
    (heads_dir / "late.md").write_bytes(
        render(Head(50, "Late", None, None, None, (9,), False), [Trigger(9, ("x",))]).encode()
    )

    assert len(store.scan_heads()) == 2
    assert len(index) == 1


def test_create_head_does_not_build_the_index(store, monkeypatch):
    scans = []
    monkeypatch.setattr(heads_module, "scan_directory", lambda folder: scans.append(folder))

    make_head(store)
    make_head(store, "Another title")

    assert scans == []


def test_the_index_is_updated_by_create_head(store):
    assert len(store.index) == 0  # montado vazio, antes de qualquer criação

    first = make_head(store)
    second = make_head(store, "ANA LIVES IN SANTOS.", collides_with=first)

    index = store.index
    assert len(index) == 2
    assert index.get(first) == HeadEntry(first, TITLE, NAME, None, (1,), False)
    assert index.get(second).name == f"ana-lives-in-santos. ({second}).md"
    assert index.ids_for_title(TITLE) == [first]
    assert index.ids_for_title("ANA LIVES IN SANTOS.") == [second]


def test_a_head_created_before_the_index_is_in_the_index_built_later(store):
    memory_id = make_head(store)

    assert store.index.get(memory_id).name == NAME
    assert store.index.ids_for_title(TITLE) == [memory_id]


def test_the_index_is_updated_by_replace_head(store):
    memory_id = make_head(store)
    assert store.index.get(memory_id).consolidated is False

    store.replace_head(
        dataclasses.replace(
            store.read_head(memory_id), previous=99, linked_by="read", consolidated=True
        )
    )

    entry = store.index.get(memory_id)
    assert (entry.previous, entry.consolidated) == (99, True)
    assert entry.name == NAME
    assert entry.title == TITLE
    assert store.index.ids_for_title(TITLE) == [memory_id]
    assert len(store.index) == 1


def test_the_index_is_updated_by_delete_head(store):
    kept = make_head(store, "Keep me")
    gone = make_head(store)
    assert store.index.ids_for_title(TITLE) == [gone]

    store.delete_head(gone)

    assert store.index.get(gone) is None
    assert store.index.ids_for_title(TITLE) == []
    assert store.index.ids_for_title("Keep me") == [kept]
    assert len(store.index) == 1


def test_ids_for_title_is_exact_nfc_and_case_sensitive(store):
    composed = "Caf" + chr(0xE9)
    upper = make_head(store, "Ana")
    lower = make_head(store, "ana")
    accented = make_head(store, composed)

    index = store.index

    assert index.ids_for_title("Ana") == [upper]
    assert index.ids_for_title("ana") == [lower]
    assert index.ids_for_title(unicodedata.normalize("NFD", composed)) == [accented]
    assert index.ids_for_title("ANA") == []


def test_ids_for_title_lists_every_head_with_the_title_in_ascending_order(store):
    ids = [make_head(store, "Same title") for _ in range(3)]
    make_head(store, "Other title")

    assert store.index.ids_for_title("Same title") == ids == sorted(ids)


def test_ids_for_title_stays_in_ascending_order_after_the_first_head_is_replaced(store):
    ids = [make_head(store, "Same title") for _ in range(3)]

    store.replace_head(dataclasses.replace(store.read_head(ids[0]), consolidated=True))

    assert store.index.ids_for_title("Same title") == ids


def test_every_handle_is_closed_before_a_replace_or_a_delete(store, heads_dir):
    memory_id = make_head(store)

    store.read_head(memory_id)  # no Windows, um handle esquecido faria a troca e o delete falharem
    store.scan_heads()
    store.replace_head(dataclasses.replace(store.read_head(memory_id), consolidated=True))
    store.read_head(memory_id)
    store.scan_heads()
    store.delete_head(memory_id)

    assert names(heads_dir) == []


def test_ids_for_title_of_an_unknown_title_is_empty(store):
    make_head(store)

    assert store.index.ids_for_title("Nobody") == []


def test_ids_for_title_refuses_an_invalid_title(store):
    with pytest.raises(StorageError, match="empty"):
        store.index.ids_for_title("  ")


def test_ids_for_title_returns_a_copy_that_does_not_change_the_index(store):
    memory_id = make_head(store)
    answer = store.index.ids_for_title(TITLE)

    answer.append(999)

    assert store.index.ids_for_title(TITLE) == [memory_id]


def test_the_index_refuses_two_files_with_the_same_id_and_names_both(store, heads_dir):
    make_head(store)
    (heads_dir / "copy.md").write_bytes((heads_dir / NAME).read_bytes())

    with pytest.raises(StorageError, match=rf"head id 1 is in two files: {NAME} and copy.md"):
        _ = store.index
    with pytest.raises(StorageError, match="is in two files"):  # nada é escondido na segunda vez
        _ = store.index


def test_head_index_add_remove_and_replace_keep_both_maps_consistent():
    entry = HeadEntry(1, "One", "one.md", None, (1,), False)
    index = HeadIndex([entry])

    assert 1 in index
    assert 2 not in index
    assert list(index) == [entry]

    changed = dataclasses.replace(entry, consolidated=True)
    index.replace(changed)
    assert index.get(1) == changed
    assert index.ids_for_title("One") == [1]

    index.remove(1)
    assert len(index) == 0
    assert index.ids_for_title("One") == []


def test_head_index_refuses_a_duplicate_id_a_missing_removal_and_a_missing_replace():
    entry = HeadEntry(1, "One", "one.md", None, (1,), False)
    index = HeadIndex([entry])

    with pytest.raises(StorageError, match="is in two files"):
        index.add(dataclasses.replace(entry, name="other.md"))
    with pytest.raises(StorageError, match="not in the index"):
        index.remove(2)
    with pytest.raises(StorageError, match="not in the index"):
        index.replace(dataclasses.replace(entry, id=2))
    assert len(index) == 1


def test_head_store_refuses_a_database_opened_only_to_read(layout):
    with Store.open(layout):
        pass

    with (
        Database.open(layout, write=False) as database,
        pytest.raises(StorageError, match="opened to write"),
    ):
        HeadStore(database, layout.heads_dir)


# ------------------------------------------- primitivos por nome de arquivo (M1.5, sem índice)


def test_read_file_reads_a_head_by_name_without_building_the_index(store, heads_dir):
    memory_id = make_head(store, excerpts=("one", "two"))

    file = store.heads.read_file(NAME)

    assert file.name == NAME
    assert file.head.id == memory_id
    assert file.body == render_body(store.db.triggers_of(memory_id))
    assert store.heads._index is None  # nem varredura nem índice


def test_read_file_of_an_absent_name_is_none_and_of_a_malformed_file_is_an_error(store, heads_dir):
    (heads_dir / "broken.md").write_bytes(b"not a head")

    assert store.heads.read_file("absent.md") is None
    with pytest.raises(StorageError, match="broken.md"):
        store.heads.read_file("broken.md")


def test_replace_file_swaps_a_file_by_name_and_leaves_an_unbuilt_index_alone(store, heads_dir):
    memory_id = make_head(store)
    head = dataclasses.replace(store.read_head(memory_id), consolidated=True)
    store.heads._index = None  # `read_head` montou o índice: volta ao estado "não montado"

    store.heads.replace_file(NAME, head)

    assert store.heads._index is None
    assert names(heads_dir) == [NAME]  # sem `.tmp`
    assert store.heads.read_file(NAME).head.consolidated is True


def test_replace_file_keeps_a_built_index_in_step(store, heads_dir):
    memory_id = make_head(store)
    head = dataclasses.replace(store.read_head(memory_id), consolidated=True)  # monta o índice

    store.heads.replace_file(NAME, head)

    assert store.index.get(memory_id).consolidated is True


def test_replace_file_calls_the_after_tmp_hook_with_the_temp_file_and_the_old_file_in_place(
    store, heads_dir
):
    memory_id = make_head(store)
    head = dataclasses.replace(store.read_head(memory_id), consolidated=True)
    old = (heads_dir / NAME).read_bytes()
    seen = []

    def hook(name):
        seen.append((name, names(heads_dir), (heads_dir / NAME).read_bytes() == old))

    store.heads.replace_file(NAME, head, hook=hook)

    assert seen == [("after_tmp", [NAME, NAME + ".tmp"], True)]


def test_replace_file_of_an_absent_name_is_an_error_and_writes_nothing(store, heads_dir):
    memory_id = make_head(store)
    head = store.read_head(memory_id)

    with pytest.raises(StorageError, match="does not exist"):
        store.heads.replace_file("absent.md", head)

    assert names(heads_dir) == [NAME]


def test_delete_file_deletes_by_name_and_removes_the_entry_of_a_built_index(store, heads_dir):
    memory_id = make_head(store)
    assert store.index.get(memory_id) is not None

    store.heads.delete_file(NAME, memory_id)

    assert names(heads_dir) == []
    assert store.index.get(memory_id) is None


def test_delete_file_keeps_the_index_entry_of_another_file_with_the_same_id(store, heads_dir):
    memory_id = make_head(store)
    assert store.index.get(memory_id).name == NAME  # montado antes de a cópia aparecer
    (heads_dir / "copy.md").write_bytes((heads_dir / NAME).read_bytes())

    store.heads.delete_file("copy.md", memory_id)  # o `.md` apagado não é o do índice

    assert store.index.get(memory_id).name == NAME


def test_delete_file_does_not_build_the_index_and_refuses_an_absent_name(store, heads_dir):
    memory_id = make_head(store)

    store.heads.delete_file(NAME, memory_id)
    with pytest.raises(StorageError, match="cannot delete the file"):
        store.heads.delete_file(NAME, memory_id)

    assert store.heads._index is None


def test_published_name_finds_the_natural_name_then_the_suffixed_one_and_otherwise_none(
    store, heads_dir
):
    first = make_head(store, "Ana")
    second = make_head(store, "ANA")  # `ana (2).md`

    assert store.heads.published_name(first, "Ana") == "ana.md"
    assert store.heads.published_name(second, "ANA") == "ana (2).md"
    assert store.heads.published_name(99, "ANA") is None
    assert store.heads.published_name(second, "Other title") is None


def test_published_name_ignores_a_file_that_has_another_id_and_reads_at_most_two_files(
    store, heads_dir, monkeypatch
):
    make_head(store, "Ana")  # `ana.md` é do `head` 1
    reads = []
    original = heads_module._read
    monkeypatch.setattr(
        heads_module, "_read", lambda path: reads.append(path.name) or original(path)
    )

    assert store.heads.published_name(7, "Ana") is None  # o `ana.md` existe, mas é do `id` 1

    assert reads == ["ana.md"]  # `ana (7).md` nem existe: não é lido


def test_finish_create_publishes_the_missing_file_from_sqlite_and_does_nothing_when_it_exists(
    store, heads_dir
):
    event_id = new_event(store)
    with pytest.raises(InjectedFailure):
        store.create_head(
            TITLE,
            triggers=[Trigger(event_id, ("x",))],
            hook=lambda n: n == "after_step_1" and raise_injected(n),
        )
    pending = store.db.pending_creates()[0]
    assert names(heads_dir) == []

    assert store.heads.finish_create(pending) is True
    published = (heads_dir / NAME).read_bytes()
    assert store.heads.finish_create(pending) is False

    assert (heads_dir / NAME).read_bytes() == published
    assert names(heads_dir) == [NAME]
    assert parse_bytes(published, NAME)[0].events == (event_id,)


def test_finish_create_uses_the_id_suffix_when_the_natural_name_belongs_to_another_head(
    store, heads_dir
):
    make_head(store, "Ana")
    event_id = new_event(store)
    with pytest.raises(InjectedFailure):
        store.create_head(
            "ANA",
            triggers=[Trigger(event_id, ("x",))],
            hook=lambda n: n == "after_step_1" and raise_injected(n),
        )

    assert store.heads.finish_create(store.db.pending_creates()[0]) is True

    assert names(heads_dir) == ["ana (2).md", "ana.md"]


def test_remove_temp_files_deletes_only_md_tmp_files_and_counts_them(store, heads_dir):
    make_head(store)
    for name in ("a.md.tmp", "b.md.tmp"):
        (heads_dir / name).write_bytes(b"x")
    for name in ("c.tmp", "d.md", "Thumbs.db"):
        (heads_dir / name).write_bytes(b"x")

    assert store.heads.remove_temp_files() == 2
    assert store.heads.remove_temp_files() == 0

    assert names(heads_dir) == ["Thumbs.db", NAME, "c.tmp", "d.md"]


def test_remove_temp_files_turns_an_unlink_error_into_a_storage_error(
    store, heads_dir, monkeypatch
):
    (heads_dir / "a.md.tmp").write_bytes(b"x")

    def refuse(path):
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(heads_module.os, "unlink", refuse)

    with pytest.raises(StorageError, match="cannot delete the temporary file"):
        store.heads.remove_temp_files()


def test_remove_temp_files_of_a_missing_folder_is_an_error(store, heads_dir):
    for path in heads_dir.iterdir():
        path.unlink()
    heads_dir.rmdir()

    with pytest.raises(StorageError, match="cannot list the heads folder"):
        store.heads.remove_temp_files()


# ---------------------------------------------------------------- medição (M1.4.3)


@pytest.mark.slow
def test_the_index_answers_title_to_ids_in_under_a_millisecond_with_5000_heads(layout):
    """5.000 `head`s sintéticos: consulta `title -> ids` e montagem do índice (RNF-05, D-E1-6).

    O tempo de montagem é só registrado (`print`, visto com `pytest -s`): depende do antivírus
    (achado 11). A consulta é assertada (p99 abaixo de 1 ms).
    """
    total = 5000
    layout.create()
    taken: set[str] = set()
    titles = []
    for position in range(total):
        memory_id = position + 1
        kept = position if position >= 10 else 0  # os 10 primeiros repetem o `title` (collision)
        title = f"Person {kept} works in City {kept % 97}."
        name = (
            file_name(title)
            if file_name(title) not in taken
            else file_name_with_id(title, memory_id)
        )
        taken.add(name)
        titles.append(title)
        head = Head(memory_id, title, None, None, None, (memory_id,), True)
        text = render(head, [Trigger(memory_id, ("excerpt one", "excerpt two"))])
        (layout.heads_dir / name).write_bytes(text.encode("utf-8"))

    with Store.open(layout) as cold:  # logo depois de escrever: a leitura mais lenta (achado 11)
        started = time.perf_counter()
        cold_index = cold.index
        cold_build = time.perf_counter() - started
    with Store.open(layout) as warm:
        started = time.perf_counter()
        index = warm.index
        warm_build = time.perf_counter() - started

    assert len(cold_index) == len(index) == total
    durations = []
    for title in titles:
        started = time.perf_counter_ns()
        ids = index.ids_for_title(title)
        durations.append(time.perf_counter_ns() - started)
        assert ids
    durations.sort()
    print(
        f"\nM1.4.3: montagem logo apos escrever {cold_build:.2f} s, montagem aquecida "
        f"{warm_build:.2f} s; consulta title->ids em {total} consultas: mediana "
        f"{durations[total // 2] / 1000:.1f} us, p99 {durations[total * 99 // 100] / 1000:.1f} us, "
        f"maxima {durations[-1] / 1000:.1f} us"
    )
    assert len(index.ids_for_title("Person 0 works in City 0.")) == 10
    # p99 das 5.000 consultas: menos de 1 ms (a máxima é só registrada: um tique do sistema
    # operacional no meio de uma consulta não é defeito do índice)
    assert durations[total * 99 // 100] < 1_000_000
