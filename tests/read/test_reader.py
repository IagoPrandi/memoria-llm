import hashlib
from dataclasses import dataclass
from time import perf_counter

import pytest

from llm_memory.read import ReadError, list_heads, open_event, open_memory
from llm_memory.read.reader import EVENT_FULL_LIMIT, EVENT_WINDOW, PARAPHRASE_PREFIX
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
        "I live in Rio.", "2020", "chat", STAMP, [("Lives in Rio", "d", ["I live in Rio"], False)]
    )
    store.record_new_root(old, **DECISION)
    _, (home,) = store.add_event_with_heads(
        "Now I live in Lisbon.",
        None,
        None,
        STAMP,
        [("Lives in Lisbon", "d", ["Now I live in Lisbon"], False)],
    )
    store.record_supersede(home, old, **DECISION)
    batch_event, (pending, merged, isolated) = store.add_event_with_heads(
        "Lisbon is sunny. I like Lisbon. Rio was hot.",
        None,
        None,
        STAMP,
        [
            ("Likes sun", "d", ["Lisbon is sunny"], False),
            ("Likes Lisbon", "d", ["I like Lisbon"], False),
            ("Rio was hot", "d", ["Rio was hot"], False),
        ],
    )
    store.record_merge(merged, home, **DECISION)
    store.record_late_event(isolated, old, **DECISION)
    return World(old, home, pending, merged, isolated, first_event, batch_event)


def test_list_heads_returns_every_head_by_id_pending_included(store, world):
    assert list_heads(store) == {
        "heads": [
            {
                "id": world.home,
                "title": "Lives in Lisbon",
                "triggers": ["d", "d"],
                "previous": world.old,
            },
            {"id": world.pending, "title": "Likes sun", "triggers": ["d"]},
        ]
    }


def test_list_heads_gives_the_descriptions_of_a_merged_head_by_event_id(store):
    _, (home,) = store.add_event_with_heads(
        "Now I live in Lisbon.",
        None,
        None,
        STAMP,
        [("Lives in Lisbon", "from the move", ["Now"], False)],
    )
    store.record_new_root(home, **DECISION)
    _, (merged,) = store.add_event_with_heads(
        "I like Lisbon.",
        None,
        None,
        STAMP,
        [("Likes Lisbon", "from the opinion", ["I like"], False)],
    )
    store.record_merge(merged, home, **DECISION)

    assert list_heads(store) == {
        "heads": [
            {
                "id": home,
                "title": "Lives in Lisbon",
                "triggers": ["from the move", "from the opinion"],
            }
        ]
    }


def test_list_heads_prefixes_the_marked_descriptions_and_keeps_triggers_as_strings(store):
    _, (home,) = store.add_event_with_heads(
        "Now I live in Lisbon.",
        None,
        None,
        STAMP,
        [("Lives in Lisbon", "user likes jazz", ["Now"], True)],
    )
    store.record_new_root(home, **DECISION)
    _, (merged,) = store.add_event_with_heads(
        "I like Lisbon.", None, None, STAMP, [("Likes Lisbon", "I like", ["I like"], False)]
    )
    store.record_merge(merged, home, **DECISION)

    assert list_heads(store) == {
        "heads": [
            {
                "id": home,
                "title": "Lives in Lisbon",
                "triggers": ["[paraphrase] user likes jazz", "I like"],
            }
        ]
    }
    assert PARAPHRASE_PREFIX == "[paraphrase] "


def test_a_marked_trigger_copied_by_a_merge_keeps_the_mark_in_list_heads_and_open_memory(store):
    _, (home,) = store.add_event_with_heads(
        "Now I live in Lisbon.",
        None,
        None,
        STAMP,
        [("Lives in Lisbon", "from move", ["Now"], False)],
    )
    store.record_new_root(home, **DECISION)
    _, (merged,) = store.add_event_with_heads(
        "I like Lisbon.", None, None, STAMP, [("Likes Lisbon", "jazz", ["I like"], True)]
    )
    store.record_merge(merged, home, **DECISION)

    assert list_heads(store)["heads"][0]["triggers"] == ["from move", "[paraphrase] jazz"]
    triggers = open_memory(store, home)["triggers"]
    assert [(t["description"], t["paraphrase"]) for t in triggers] == [
        ("from move", False),
        ("jazz", True),
    ]


def test_list_heads_without_triggers_has_the_format_without_the_key(store, world):
    assert list_heads(store, with_triggers=False) == {
        "heads": [
            {"id": world.home, "title": "Lives in Lisbon", "previous": world.old},
            {"id": world.pending, "title": "Likes sun"},
        ]
    }


def test_list_heads_leaves_out_the_previous_key_of_a_head_without_previous(store, world):
    items = {item["id"]: item for item in list_heads(store)["heads"]}

    assert "previous" not in items[world.pending]
    assert items[world.home]["previous"] == world.old


def test_open_memory_of_a_consolidated_head(store, world):
    assert open_memory(store, world.home) == {
        "id": world.home,
        "title": "Lives in Lisbon",
        "state": "head",
        "consolidated": True,
        "previous": world.old,
        "previous_title": "Lives in Rio",
        "triggers": [
            {
                "event_id": world.first_event + 1,
                "description": "d",
                "paraphrase": False,
                "excerpts": ["Now I live in Lisbon"],
            },
            {
                "event_id": world.batch_event,
                "description": "d",
                "paraphrase": False,
                "excerpts": ["I like Lisbon"],
            },
        ],
        "events": [
            {
                "id": world.first_event + 1,
                "date": None,
                "text": "Now I live in Lisbon.",
                "truncated": False,
            },
            {
                "id": world.batch_event,
                "date": None,
                "text": "Lisbon is sunny. I like Lisbon. Rio was hot.",
                "truncated": False,
            },
        ],
    }


def test_open_memory_of_a_pending_head_is_not_consolidated_and_stays_pending(store, world):
    result = open_memory(store, world.pending)

    assert result["consolidated"] is False
    assert result["state"] == "head"
    assert result["previous"] is None
    assert "previous_title" not in result
    assert store.get_head(world.pending).consolidated is False


def test_open_memory_of_the_depths_is_consolidated_and_exposes_no_successor(store, world):
    result = open_memory(store, world.old)

    assert result == {
        "id": world.old,
        "title": "Lives in Rio",
        "state": "depths",
        "consolidated": True,
        "previous": None,
        "triggers": [
            {
                "event_id": world.first_event,
                "description": "d",
                "paraphrase": False,
                "excerpts": ["I live in Rio"],
            }
        ],
        "events": [
            {"id": world.first_event, "date": "2020", "text": "I live in Rio.", "truncated": False}
        ],
    }
    assert "Lisbon" not in repr(result)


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


def test_open_memory_leaves_the_database_file_unchanged(store, world, tmp_path):
    db_path = Layout(tmp_path / "dados").db_path

    def digest() -> str:
        return hashlib.sha256(db_path.read_bytes()).hexdigest()

    before = digest()
    for memory_id in (world.home, world.pending, world.old):
        open_memory(store, memory_id)
    list_heads(store)
    open_event(store, world.batch_event)

    assert digest() == before


def test_open_memory_events_come_in_event_id_order_with_the_date_of_occurred_at(store):
    first, (_,) = store.add_event_with_heads(
        "one A", "2026-12-01T10:00:00Z", None, STAMP, [("Shared", "d", ["A"], False)]
    )
    second, (shared,) = store.add_event_with_heads(
        "two B", None, None, STAMP, [("Shared again", "d", ["B"], False)]
    )
    store.db.conn.execute(
        "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
        "VALUES (?, ?, ?, 'd', 0)",
        (first, shared, '["one"]'),
    )

    events = open_memory(store, shared)["events"]

    assert [(e["id"], e["date"]) for e in events] == [(first, "2026-12-01"), (second, None)]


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


def long_event(store, text: str, excerpts: list[str], occurred_at=None) -> tuple[int, int]:
    event_id, (memory_id,) = store.add_event_with_heads(
        text, occurred_at, None, STAMP, [("Long", "d", excerpts, False)]
    )
    return event_id, memory_id


GAP = "[…]"


def test_an_event_with_exactly_the_full_limit_comes_whole(store):
    text = "needle" + "a" * (EVENT_FULL_LIMIT - 6)
    event_id, memory_id = long_event(store, text, ["needle"])

    (event,) = open_memory(store, memory_id)["events"]

    assert len(text) == EVENT_FULL_LIMIT
    assert event == {"id": event_id, "date": None, "text": text, "truncated": False}


def test_an_event_one_character_over_the_limit_is_cut_around_the_excerpt(store):
    text = "needle" + "a" * (EVENT_FULL_LIMIT - 5)
    event_id, memory_id = long_event(store, text, ["needle"])

    (event,) = open_memory(store, memory_id)["events"]

    assert len(text) == EVENT_FULL_LIMIT + 1
    assert event == {
        "id": event_id,
        "date": None,
        "text": "needle" + "a" * EVENT_WINDOW + f"\n{GAP}",
        "truncated": True,
    }
    assert open_event(store, event_id)["text"] == text


def test_distant_excerpts_become_separate_pieces_in_position_order_with_markers(store):
    text = "a" * 5000 + "ONE" + "b" * 5000 + "TWO" + "c" * EVENT_FULL_LIMIT
    _, memory_id = long_event(store, text, ["TWO", "ONE"])

    (event,) = open_memory(store, memory_id)["events"]

    first = text[5000 - EVENT_WINDOW : 5003 + EVENT_WINDOW]
    second = text[10003 - EVENT_WINDOW : 10006 + EVENT_WINDOW]
    assert event["text"] == f"{GAP}\n{first}\n{GAP}\n{second}\n{GAP}"
    assert event["truncated"] is True


def test_overlapping_and_touching_windows_become_one_piece(store):
    overlapping = "a" * 5000 + "ONE" + "b" * 1500 + "TWO" + "c" * EVENT_FULL_LIMIT
    touching = "a" * 5000 + "ONE" + "b" * 2000 + "TWO" + "c" * EVENT_FULL_LIMIT
    _, over_id = long_event(store, overlapping, ["ONE", "TWO"])
    _, touch_id = long_event(store, touching, ["ONE", "TWO"])

    (over,) = open_memory(store, over_id)["events"]
    (touch,) = open_memory(store, touch_id)["events"]

    assert over["text"] == f"{GAP}\n{overlapping[4000 : 6503 + 3 + EVENT_WINDOW]}\n{GAP}"
    assert touch["text"] == f"{GAP}\n{touching[4000 : 7003 + 3 + EVENT_WINDOW]}\n{GAP}"
    assert over["text"].count(GAP) == touch["text"].count(GAP) == 2


def test_an_excerpt_at_the_end_has_no_closing_marker(store):
    text = "a" * EVENT_FULL_LIMIT + "END"
    _, memory_id = long_event(store, text, ["END"])

    (event,) = open_memory(store, memory_id)["events"]

    assert event["text"] == f"{GAP}\n" + text[-3 - EVENT_WINDOW :]


def test_a_cut_event_uses_the_first_occurrence_of_the_excerpt(store):
    text = "a" * 5000 + "ONE" + "b" * 5000 + "ONE" + "c" * EVENT_FULL_LIMIT
    _, memory_id = long_event(store, text, ["ONE"])

    (event,) = open_memory(store, memory_id)["events"]

    assert event["text"] == f"{GAP}\n{text[4000:6003]}\n{GAP}"


def test_a_cut_event_keeps_the_date_of_the_event(store):
    text = "needle" + "a" * EVENT_FULL_LIMIT
    _, memory_id = long_event(store, text, ["needle"], occurred_at="2026-12-01T08:00:00Z")

    (event,) = open_memory(store, memory_id)["events"]

    assert (event["date"], event["truncated"]) == ("2026-12-01", True)


def test_an_excerpt_missing_from_a_long_event_is_a_read_error_with_both_ids(store):
    text = "needle" + "a" * EVENT_FULL_LIMIT
    event_id, memory_id = long_event(store, text, ["needle"])
    store.db.conn.execute("DROP TRIGGER triggers_no_update")
    store.db.conn.execute("UPDATE triggers SET excerpts = '[\"absent\"]'")

    with pytest.raises(ReadError) as error:
        open_memory(store, memory_id)

    assert str(error.value) == (
        f"excerpt of memory {memory_id} is not in the text of event {event_id}"
    )


def test_a_trigger_from_a_missing_event_is_a_read_error(store, world, monkeypatch):
    monkeypatch.setattr(store, "get_event", lambda event_id: None)

    with pytest.raises(ReadError) as error:
        open_memory(store, world.old)

    assert (
        str(error.value)
        == f"memory {world.old} has a trigger from missing event {world.first_event}"
    )


def test_a_previous_that_does_not_exist_is_a_read_error(store, world, monkeypatch):
    monkeypatch.setattr(store, "get_memory", lambda memory_id: None)

    with pytest.raises(ReadError) as error:
        open_memory(store, world.home)

    assert str(error.value) == (
        f"memory {world.home} has a previous {world.old} that does not exist"
    )


@pytest.mark.slow
def test_list_heads_with_5000_heads_takes_under_one_second(store):
    store.add_event_with_heads(
        "x", None, None, STAMP, [(f"Title {n}", "d", ["x"], False) for n in range(5000)]
    )

    start = perf_counter()
    result = list_heads(store)
    elapsed = perf_counter() - start

    assert len(result["heads"]) == 5000
    assert elapsed < 1.0
