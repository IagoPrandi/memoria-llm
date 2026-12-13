import dataclasses
import sqlite3

import pytest

from llm_memory.storage import Database, Layout, RecoveryReport, StorageError, Store, Trigger


@pytest.fixture
def layout(tmp_path):
    return Layout(tmp_path / "dados")


def test_open_creates_the_folders_and_the_database_on_demand(layout):
    assert not layout.home.exists()

    with Store.open(layout):
        assert layout.db_path.is_file()
        assert layout.heads_dir.is_dir()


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


def test_add_event_returns_the_id_and_stores_the_event(layout):
    with Store.open(layout) as store:
        first = store.add_event("some text", "2026-12-01", "chat", "2026-12-13T00:00:00Z")
        second = store.add_event("other text", None, None, "2026-12-13T00:00:01Z")

        assert (first, second) == (1, 2)
        event = store.db.get_event(first)
        assert (event.text, event.occurred_at, event.source) == ("some text", "2026-12-01", "chat")
        assert event.received_at == "2026-12-13T00:00:00Z"


def test_the_facade_passes_each_head_operation_to_the_head_store(layout):
    with Store.open(layout) as store:
        event_id = store.add_event("e", None, None, "2026-12-13T00:00:00Z")
        calls = []

        first = store.create_head("Ana lives in Santos.", triggers=[Trigger(event_id, ("x",))])
        event_id = store.add_event("e2", None, None, "2026-12-13T00:00:00Z")
        memory_id = store.create_head(
            "Ana lives in Santos.",
            triggers=[Trigger(event_id, ("x",))],
            collides_with=first,
            hook=calls.append,
        )
        head = store.read_head(memory_id)
        assert head.collides_with == first
        store.replace_head(dataclasses.replace(head, consolidated=True), hook=calls.append)

        assert calls == [
            "before_commit",
            "after_step_1",
            "after_tmp",
            "after_link",
            "after_step_2",
            "after_step_3",
            "after_tmp",
        ]
        assert [file.head.id for file in store.scan_heads()] == [first, memory_id]
        assert store.index.ids_for_title("Ana lives in Santos.") == [first, memory_id]
        assert store.read_head(memory_id).consolidated is True

        store.delete_head(memory_id)

        assert [file.head.id for file in store.scan_heads()] == [first]
        assert store.index.get(memory_id) is None


# ------------------------------------------------------------------ recovery na abertura (M1.5)


class Crash(Exception):
    """Queda injetada pelo teste."""


def crash_at(point):
    def hook(name):
        if name == point:
            raise Crash(name)

    return hook


def test_open_without_anything_pending_keeps_an_empty_recovery_report(layout):
    with Store.open(layout) as store:
        assert store.recovery_report == RecoveryReport()
        assert store.recovery_report.did_nothing


def test_open_runs_the_recovery_and_keeps_its_report(layout):
    with Store.open(layout) as store:
        event_id = store.add_event("e", None, None, "2026-12-13T00:00:00Z")
        with pytest.raises(Crash):
            store.create_head(
                "Ana", triggers=[Trigger(event_id, ("x",))], hook=crash_at("after_step_1")
            )
        assert not (layout.heads_dir / "ana.md").exists()

    with Store.open(layout) as reopened:
        assert (layout.heads_dir / "ana.md").is_file()  # o `recovery` terminou a criação
        assert reopened.recovery_report == RecoveryReport(
            heads_republished=(1,), creates_closed=(1,)
        )
        assert reopened.db.pending_creates() == []
        assert reopened.index.ids_for_title("Ana") == [
            1
        ]  # o índice nasce depois, do disco recuperado


def test_open_does_not_build_the_index_when_it_recovers(layout):
    with Store.open(layout) as store:
        event_id = store.add_event("e", None, None, "2026-12-13T00:00:00Z")
        with pytest.raises(Crash):
            store.create_head(
                "Ana", triggers=[Trigger(event_id, ("x",))], hook=crash_at("after_tmp")
            )

    with Store.open(layout) as reopened:
        assert reopened.heads._index is None


def test_open_closes_the_database_when_the_recovery_fails(layout, monkeypatch):
    closed = []
    original = Database.close

    def close(self):
        closed.append(self.path)
        original(self)

    def failing_recover(self, **kwargs):
        raise StorageError("recovery failed")

    monkeypatch.setattr(Database, "close", close)
    monkeypatch.setattr(Store, "recover", failing_recover)

    with pytest.raises(StorageError, match="recovery failed"):
        Store.open(layout)

    assert closed == [layout.db_path]


def test_the_facade_exposes_exit_surface_and_recover(layout):
    with Store.open(layout) as store:
        first = store.add_event("e", None, None, "2026-12-13T00:00:00Z")
        old = store.create_head("Old", triggers=[Trigger(first, ("x",))])
        new = store.create_head(
            "New", triggers=[Trigger(store.add_event("f", None, None, "t"), ("y",))]
        )

        with pytest.raises(Crash):
            store.exit_surface(
                old,
                kind="superseded",
                successor=new,
                linked_by="read",
                hook=crash_at("after_step_1"),
            )
        report = store.recover()

        assert report.exits_closed == (old,)
        assert store.read_head(new).previous == old
        assert store.index.get(old) is None
