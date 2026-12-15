import pytest

from llm_memory.storage import Layout, StorageError, Store, Trigger
from llm_memory.storage.check import check


@pytest.fixture
def layout(tmp_path):
    return Layout(tmp_path / "dados")


@pytest.fixture
def store(layout):
    with Store.open(layout) as opened:
        yield opened


def dump(store: Store) -> list[str]:
    return list(store.db.conn.iterdump())


def new_event(store: Store, text: str = "e") -> int:
    return store.add_event(text, None, None, "2026-12-13T00:00:00Z")


def new_head(store: Store, title: str = "t", *events: int, excerpts=("x",)) -> int:
    if not events:
        events = (new_event(store),)
    return store.create_head(title, triggers=[Trigger(e, excerpts, "d", False) for e in events])


def memory_columns(store: Store, memory_id: int) -> tuple:
    memory = store.get_memory(memory_id)
    return (
        memory.title,
        memory.previous_id,
        memory.isolated,
        memory.merged_into,
        memory.linked_by,
    )


def refused(store: Store, rule: str, leaving: int, **arguments) -> None:
    """O passo 0 recusa a saída (`StorageError` com o caminho e a regra) e o banco não muda."""
    before = dump(store)

    with pytest.raises(StorageError, match=rule) as error:
        store.exit_surface(leaving, **arguments)

    assert str(store.db.path) in str(error.value)
    assert dump(store) == before
    assert not store.db.conn.in_transaction


# ---------------------------------------------------------------- passo 0: recusas


def test_unknown_kind_is_refused(store):
    refused(store, "unknown exit kind", new_head(store), kind="split")


def test_isolated_with_a_successor_is_refused(store):
    refused(
        store, "takes no successor", new_head(store), kind="isolated", successor=new_head(store)
    )


def test_isolated_with_linked_by_is_refused(store):
    refused(store, "takes no linked_by", new_head(store), kind="isolated", linked_by="ingestion")


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_superseded_and_merged_without_a_successor_are_refused(store, kind):
    refused(store, "needs a successor", new_head(store), kind=kind, linked_by="ingestion")


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_superseded_and_merged_without_linked_by_are_refused(store, kind):
    refused(store, "needs linked_by", new_head(store), kind=kind, successor=new_head(store))


@pytest.mark.parametrize("kind", ["superseded", "merged"])
@pytest.mark.parametrize("linked_by", ["read", "outro"])
def test_linked_by_outside_ingestion_and_periodic_is_refused(store, kind, linked_by):
    refused(
        store,
        "linked_by must be one of",
        new_head(store),
        kind=kind,
        successor=new_head(store),
        linked_by=linked_by,
    )


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_a_head_cannot_be_its_own_successor(store, kind):
    head = new_head(store)

    refused(store, "its own successor", head, kind=kind, successor=head, linked_by="ingestion")


def test_leaving_that_is_not_a_head_is_refused(store):
    refused(store, "is not in heads", 999, kind="isolated")


def test_leaving_that_is_already_in_memories_is_refused(store):
    head = new_head(store)
    store.exit_surface(head, kind="isolated")
    store.db.conn.execute(
        "INSERT INTO heads (id, title, previous_id, linked_by, consolidated) "
        "VALUES (?, 't', NULL, NULL, 0)",
        (head,),
    )  # defeito de propósito: o mesmo `id` em `heads` e em `memories`

    refused(store, "already in memories", head, kind="isolated")


@pytest.mark.parametrize("kind", ["isolated", "merged"])
def test_isolated_and_merged_cannot_leave_a_head_that_has_a_previous(store, kind):
    old, newer, successor = new_head(store), new_head(store), new_head(store)
    store.exit_surface(old, kind="superseded", successor=newer, linked_by="ingestion")

    refused(
        store,
        f"a {kind} exit cannot leave head {newer}: it has a previous",
        newer,
        kind=kind,
        successor=None if kind == "isolated" else successor,
        linked_by=None if kind == "isolated" else "ingestion",
    )


def test_superseded_leaving_with_a_previous_that_is_not_in_memories_is_refused(store):
    leaving, successor = new_head(store), new_head(store)
    stray = new_head(store)
    store.db.conn.execute("PRAGMA foreign_keys=OFF")  # defeito de propósito
    store.db.conn.execute(
        "UPDATE heads SET previous_id = ?, linked_by = 'ingestion' WHERE id = ?", (stray, leaving)
    )
    store.db.conn.execute("PRAGMA foreign_keys=ON")

    refused(
        store,
        f"head {leaving} has previous {stray}, which is not in memories",
        leaving,
        kind="superseded",
        successor=successor,
        linked_by="ingestion",
    )


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_a_successor_that_is_not_a_head_is_refused(store, kind):
    refused(
        store, "is not in heads", new_head(store), kind=kind, successor=999, linked_by="ingestion"
    )


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_a_successor_that_is_already_in_memories_is_refused(store, kind):
    leaving, successor = new_head(store), new_head(store)
    store.db.conn.execute(
        "INSERT INTO memories (id, title, isolated) VALUES (?, 't', 1)", (successor,)
    )  # defeito de propósito: o sucessor também está em `memories`

    refused(
        store,
        f"successor {successor} is already in memories",
        leaving,
        kind=kind,
        successor=successor,
        linked_by="ingestion",
    )


def test_superseded_with_a_successor_that_already_has_a_previous_is_refused(store):
    first, second, leaving = new_head(store), new_head(store), new_head(store)
    store.exit_surface(first, kind="superseded", successor=second, linked_by="ingestion")

    refused(
        store,
        f"successor {second} already has a previous",
        leaving,
        kind="superseded",
        successor=second,
        linked_by="periodic",
    )


def test_merged_with_an_event_in_common_with_the_successor_is_refused(store):
    shared, own = new_event(store), new_event(store)
    leaving = new_head(store, "a", shared)
    successor = store.create_head(
        "b", triggers=[Trigger(shared, ("y",), "d", False), Trigger(own, ("z",), "d", False)]
    )

    refused(
        store,
        f"shares events \\[{shared}\\] with successor {successor}",
        leaving,
        kind="merged",
        successor=successor,
        linked_by="ingestion",
    )


# ---------------------------------------------------------------- efeito de cada saída


def test_superseded_moves_leaving_to_memories_and_links_the_successor(store):
    leaving, successor = new_head(store, "velho"), new_head(store, "novo")
    leaving_triggers, successor_triggers = store.triggers_of(leaving), store.triggers_of(successor)

    store.exit_surface(leaving, kind="superseded", successor=successor, linked_by="ingestion")

    assert memory_columns(store, leaving) == ("velho", None, False, None, None)
    assert store.get_head(leaving) is None
    head = store.get_head(successor)
    assert (head.title, head.previous_id, head.linked_by, head.consolidated) == (
        "novo",
        leaving,
        "ingestion",
        True,
    )
    assert store.heads_list() == [(successor, "novo")]
    assert store.triggers_of(leaving) == leaving_triggers
    assert store.triggers_of(successor) == successor_triggers
    assert check(store.db.path.parent) == []


def test_superseded_keeps_the_previous_and_link_of_the_leaving_head(store):
    first, second, third = new_head(store, "1"), new_head(store, "2"), new_head(store, "3")
    store.exit_surface(first, kind="superseded", successor=second, linked_by="ingestion")

    store.exit_surface(second, kind="superseded", successor=third, linked_by="periodic")

    assert memory_columns(store, second) == ("2", first, False, None, "ingestion")
    assert store.get_head(third).previous_id == second
    assert store.get_head(third).linked_by == "periodic"
    assert check(store.db.path.parent) == []


def test_isolated_moves_leaving_to_memories_as_isolated_and_touches_no_other_head(store):
    leaving, other = new_head(store, "so"), new_head(store, "outro")
    other_before = store.get_head(other)
    triggers = store.triggers_of(leaving)

    store.exit_surface(leaving, kind="isolated")

    assert memory_columns(store, leaving) == ("so", None, True, None, None)
    assert store.get_head(leaving) is None
    assert store.get_head(other) == other_before
    assert store.triggers_of(leaving) == triggers
    assert check(store.db.path.parent) == []


def test_merged_points_leaving_to_the_successor_and_copies_the_triggers_with_the_paraphrase_mark(
    store,
):
    first, second, third = new_event(store), new_event(store), new_event(store)
    leaving = store.create_head(
        "a",
        triggers=[Trigger(first, ("a1", "a2"), "da1", False), Trigger(second, (), "da2", True)],
    )
    successor = store.create_head("b", triggers=[Trigger(third, ("b1",), "db1", False)])
    successor_before = store.get_head(successor)

    store.exit_surface(leaving, kind="merged", successor=successor, linked_by="periodic")

    assert memory_columns(store, leaving) == ("a", None, False, successor, "periodic")
    assert store.get_head(leaving) is None
    assert store.get_head(successor) == successor_before  # `consolidated` não muda em `merged`
    assert store.triggers_of(successor) == [
        Trigger(first, ("a1", "a2"), "da1", False),
        Trigger(second, (), "da2", True),
        Trigger(third, ("b1",), "db1", False),
    ]
    assert store.triggers_of(leaving) == [
        Trigger(first, ("a1", "a2"), "da1", False),
        Trigger(second, (), "da2", True),
    ]
    assert check(store.db.path.parent) == []


def test_merged_into_a_head_that_is_later_superseded_keeps_the_check_clean(store):
    leaving, successor, newer = new_head(store, "a"), new_head(store, "b"), new_head(store, "c")
    store.exit_surface(leaving, kind="merged", successor=successor, linked_by="ingestion")

    store.exit_surface(successor, kind="superseded", successor=newer, linked_by="periodic")

    assert check(store.db.path.parent) == []


@pytest.mark.parametrize(
    ("kind", "arguments"),
    [
        ("isolated", {}),
        ("superseded", {"linked_by": "ingestion"}),
        ("merged", {"linked_by": "ingestion"}),
    ],
)
def test_each_exit_calls_the_hook_once_with_before_commit(store, kind, arguments):
    leaving = new_head(store, "a")
    successor = None if kind == "isolated" else new_head(store, "b")
    calls = []

    store.exit_surface(leaving, kind=kind, successor=successor, hook=calls.append, **arguments)

    assert calls == ["before_commit"]
    assert store.get_head(leaving) is None


def test_a_refusal_does_not_call_the_hook(store):
    calls = []

    with pytest.raises(StorageError):
        store.exit_surface(999, kind="isolated", hook=calls.append)

    assert calls == []
