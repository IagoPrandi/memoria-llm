from dataclasses import dataclass
from time import perf_counter

import pytest

from llm_memory.read import ReadError, list_heads, open_event, open_memory
from llm_memory.storage import Layout, Store

STAMP = "2026-12-13T00:00:00Z"
DECISION = {"linked_by": "ingestion", "model": "modelo-x", "decided_at": STAMP}


@pytest.fixture(autouse=True)
def _network_blocked(block_network):
    """Nenhum teste da leitura toca a rede."""


@pytest.fixture
def store(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as opened:
        yield opened


@dataclass(frozen=True)
class World:
    old: int  # das `depths`, substituída por `home`
    home: int  # `head` consolidado com `previous = old`
    pending: int  # `head` `pending`
    merged: int  # `merged` em `home`
    isolated: int  # `isolated`
    first_event: int  # liga `old`
    batch_event: int  # liga `pending`, `merged`, `isolated` (e `home`, pela cópia do `merge`)


@pytest.fixture
def world(store) -> World:
    first_event, (old,) = store.add_event_with_heads(
        "I live in Rio.", "2020", "chat", STAMP, [("Lives in Rio", ["I live in Rio"])]
    )
    store.record_new_root(old, **DECISION)
    _, (home,) = store.add_event_with_heads(
        "Now I live in Lisbon.", None, None, STAMP, [("Lives in Lisbon", ["Now I live in Lisbon"])]
    )
    store.record_supersede(home, old, **DECISION)
    batch_event, (pending, merged, isolated) = store.add_event_with_heads(
        "Lisbon is sunny. I like Lisbon. Rio was hot.",
        None,
        None,
        STAMP,
        [
            ("Likes sun", ["Lisbon is sunny"]),
            ("Likes Lisbon", ["I like Lisbon"]),
            ("Rio was hot", ["Rio was hot"]),
        ],
    )
    store.record_merge(merged, home, **DECISION)
    store.record_late_event(isolated, old, **DECISION)
    return World(old, home, pending, merged, isolated, first_event, batch_event)


def test_list_heads_returns_every_head_by_id_pending_included(store, world):
    assert list_heads(store) == {
        "heads": [
            {"id": world.home, "title": "Lives in Lisbon"},
            {"id": world.pending, "title": "Likes sun"},
        ]
    }


def test_open_memory_of_a_consolidated_head(store, world):
    assert open_memory(store, world.home) == {
        "id": world.home,
        "title": "Lives in Lisbon",
        "state": "head",
        "consolidated": True,
        "previous": world.old,
        "triggers": [
            {"event_id": world.first_event + 1, "excerpts": ["Now I live in Lisbon"]},
            {"event_id": world.batch_event, "excerpts": ["I like Lisbon"]},
        ],
    }


def test_open_memory_of_a_pending_head_is_not_consolidated_and_stays_pending(store, world):
    result = open_memory(store, world.pending)

    assert result["consolidated"] is False
    assert result["state"] == "head"
    assert result["previous"] is None
    assert store.get_head(world.pending).consolidated is False


def test_open_memory_of_the_depths_is_consolidated_and_exposes_no_successor(store, world):
    result = open_memory(store, world.old)

    assert result == {
        "id": world.old,
        "title": "Lives in Rio",
        "state": "depths",
        "consolidated": True,
        "previous": None,
        "triggers": [{"event_id": world.first_event, "excerpts": ["I live in Rio"]}],
    }
    assert str(world.home) not in repr(result)


def test_open_memory_refuses_a_merged_memory_with_the_reason(store, world):
    with pytest.raises(ReadError) as error:
        open_memory(store, world.merged)

    assert str(error.value) == f"memory {world.merged} was merged into {world.home}"


def test_open_memory_refuses_an_isolated_memory_with_the_reason(store, world):
    with pytest.raises(ReadError) as error:
        open_memory(store, world.isolated)

    assert str(error.value) == f"memory {world.isolated} is isolated"


def test_open_memory_refuses_a_missing_id(store, world):
    with pytest.raises(ReadError) as error:
        open_memory(store, 999)

    assert str(error.value) == "no memory with id 999"


def test_open_event_lists_readable_siblings_without_duplicates_after_a_merge(store, world):
    result = open_event(store, world.batch_event)

    assert result == {
        "id": world.batch_event,
        "text": "Lisbon is sunny. I like Lisbon. Rio was hot.",
        "occurred_at": None,
        "source": None,
        "siblings": [
            {"id": world.home, "title": "Lives in Lisbon"},
            {"id": world.pending, "title": "Likes sun"},
        ],
    }


def test_open_event_does_not_expose_received_at(store, world):
    result = open_event(store, world.first_event)

    assert result["occurred_at"] == "2020"
    assert result["source"] == "chat"
    assert "received_at" not in result
    assert result["siblings"] == [{"id": world.old, "title": "Lives in Rio"}]


def test_open_event_refuses_a_missing_id(store, world):
    with pytest.raises(ReadError) as error:
        open_event(store, 999)

    assert str(error.value) == "no event with id 999"


def test_readable_siblings_leaves_out_merged_and_isolated(store, world):
    siblings = store.readable_siblings(world.batch_event)

    assert [id_ for id_, _ in siblings] == sorted([world.home, world.pending])
    assert store.readable_siblings(999) == []


@pytest.mark.slow
def test_list_heads_with_5000_heads_takes_under_one_second(store):
    store.add_event_with_heads("x", None, None, STAMP, [(f"Title {n}", ["x"]) for n in range(5000)])

    start = perf_counter()
    result = list_heads(store)
    elapsed = perf_counter() - start

    assert len(result["heads"]) == 5000
    assert elapsed < 1.0
