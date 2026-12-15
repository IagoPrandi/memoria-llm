import sqlite3

import pytest

from llm_memory.storage import Layout, StorageError, Store, Trigger


@pytest.fixture
def layout(tmp_path):
    return Layout(tmp_path / "dados")


def test_open_creates_the_folder_and_the_database_on_demand(layout):
    assert not layout.home.exists()

    with Store.open(layout):
        assert layout.db_path.is_file()

    assert [p.name for p in layout.home.iterdir()] == ["memory.db"]


def test_open_with_an_unsupported_schema_is_a_storage_error(layout):
    layout.create()
    connection = sqlite3.connect(layout.db_path)
    connection.execute("PRAGMA user_version = 9")
    connection.close()

    with pytest.raises(StorageError, match="unsupported schema version 9"):
        Store.open(layout)


def test_close_closes_the_database(layout):
    store = Store.open(layout)

    store.close()

    with pytest.raises(sqlite3.ProgrammingError):
        store.db.conn.execute("SELECT 1")


def test_the_context_manager_closes_the_database_even_after_an_error(layout):
    with pytest.raises(RuntimeError), Store.open(layout) as store:
        raise RuntimeError("boom")

    with pytest.raises(sqlite3.ProgrammingError):
        store.db.conn.execute("SELECT 1")


def test_the_facade_passes_each_operation_to_the_database(layout):
    with Store.open(layout) as store:
        first = store.add_event("some text", "2026-12-01", "chat", "2026-12-13T00:00:00Z")
        second = store.add_event("other text", None, None, "2026-12-13T00:00:01Z")
        assert (first, second) == (1, 2)

        old = store.create_head("Old", triggers=[Trigger(first, ("a",), "d", False)])
        new = store.create_head("New", triggers=[Trigger(second, ("b",), "d", False)])
        assert store.heads_list() == [(old, "Old"), (new, "New")]
        assert store.ids_for_title("Old") == [old]
        assert store.get_head(old).title == "Old"
        assert store.triggers_of(old) == [Trigger(first, ("a",), "d", False)]

        store.exit_surface(old, kind="superseded", successor=new, linked_by="ingestion")

        assert store.heads_list() == [(new, "New")]
        assert store.get_memory(old).title == "Old"
        assert store.get_head(new).previous_id == old
        assert store.get_head(new).consolidated


def test_the_facade_passes_the_hook_to_create_head_and_exit_surface(layout):
    calls = []
    with Store.open(layout) as store:
        event = store.add_event("e", None, None, "2026-12-13T00:00:00Z")
        head = store.create_head(
            "T", triggers=[Trigger(event, ("x",), "d", False)], hook=calls.append
        )
        store.exit_surface(head, kind="isolated", hook=calls.append)

    assert calls == ["before_commit", "before_commit"]


def test_the_facade_writes_an_event_with_its_heads_in_one_transaction(layout):
    calls = []
    with Store.open(layout) as store:
        event, memory_ids = store.add_event_with_heads(
            "Ana mora em Santos.",
            None,
            "chat",
            "2026-12-13T00:00:00Z",
            [("Ana lives in Santos.", "d", ["Ana mora"], False)],
            hook=calls.append,
        )

        assert calls == ["before_commit"]
        assert (event, memory_ids) == (1, [1])
        assert store.get_head(1).title == "Ana lives in Santos."
        assert store.triggers_of(1) == [Trigger(1, ("Ana mora",), "d", False)]


def _pending_head(store, event_id, title):
    return store.create_head(title, triggers=[Trigger(event_id, ("e",), "d", False)])


def test_pending_queries_return_events_and_heads_by_ascending_id(layout):
    with Store.open(layout) as store:
        first, second, third = (
            store.add_event(f"text {n}", None, None, "2026-12-13T00:00:00Z") for n in (1, 2, 3)
        )
        a = _pending_head(store, first, "a")
        b = _pending_head(store, third, "b")
        c = _pending_head(store, first, "c")
        done = _pending_head(store, second, "done")
        store.record_new_root(
            done, linked_by="ingestion", model="m", decided_at="2026-12-13T10:00:00Z"
        )

        assert store.pending_events() == [first, third]
        assert store.pending_heads_of(first) == [a, c]
        assert store.pending_heads_of(third) == [b]
        assert store.pending_heads_of(second) == []  # consolidada: não é lote


def test_pending_queries_are_empty_without_pending_heads(layout):
    with Store.open(layout) as store:
        event = store.add_event("text", None, None, "2026-12-13T00:00:00Z")

        assert store.pending_events() == []
        assert store.pending_heads_of(event) == []


def test_consolidated_heads_skips_pending_depths_and_the_excluded_events(layout):
    meta = {"linked_by": "ingestion", "model": "m", "decided_at": "2026-12-13T10:00:00Z"}
    with Store.open(layout) as store:
        e1, e2, e3 = (
            store.add_event(f"text {n}", None, None, "2026-12-13T00:00:00Z") for n in (1, 2, 3)
        )
        old = _pending_head(store, e1, "old")
        store.record_new_root(old, **meta)
        new = _pending_head(store, e2, "new")
        store.record_supersede(new, old, **meta)  # `old` vai para as `depths`
        other = _pending_head(store, e3, "other")
        store.record_new_root(other, **meta)
        _pending_head(store, e3, "pending")

        assert store.consolidated_heads() == [(new, "new"), (other, "other")]
        assert store.consolidated_heads(without_events=[e3]) == [(new, "new")]
        assert store.consolidated_heads(without_events=[e2, e3]) == []
        assert store.consolidated_heads(without_events=[e1]) == [(new, "new"), (other, "other")]


def test_get_event_goes_through_the_facade(layout):
    with Store.open(layout) as store:
        event = store.add_event("text", "2026-12-01", "chat", "2026-12-13T00:00:00Z")

        found = store.get_event(event)
        assert found is not None and found.text == "text"
        assert store.get_event(event + 1) is None
