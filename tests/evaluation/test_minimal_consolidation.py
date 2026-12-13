"""Consolidação mínima (PRD E5a, §5.4, M5a.2.3): só com `FakeClient` e `Store` em `tmp_path`."""

import dataclasses

import pytest

from llm_memory.evaluation.minimal_consolidation import (
    FINAL_INSTRUCTION,
    ConsolidationResult,
    consolidate_event,
)
from llm_memory.ingestion.ingest import ingest
from llm_memory.llm import FakeClient, LLMError
from llm_memory.storage import Layout, Store

RECEIVED = "2026-01-01T00:00:00Z"
OLD_TITLES = [
    ("The user swims 20 laps.", ["I swim 20 laps"]),
    ("The user works at the bank.", ["I work at the bank", "my desk"]),
    ("The user owns a dog.", ["a dog named Rex"]),
]
NEW_TITLES = [
    ("The user swims 40 laps.", ["I swim 40 laps"]),
    ("The user works at the library.", ["working at the library"]),
    ("The user bought goggles.", ["new goggles"]),
]


@pytest.fixture
def store(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as opened:
        yield opened


def add_event(store, memories, name="s"):
    # Os `excerpts` precisam ser literais no texto do `event`.
    text = ". ".join(excerpt for _, excerpts in memories for excerpt in excerpts)
    return store.add_event_with_heads(text, None, name, RECEIVED, memories)


@pytest.fixture
def two_events(store):
    """Três `head`s de um `event` antigo e três do `event` novo (`siblings` entre si)."""
    _, old = add_event(store, OLD_TITLES, "old")
    new_event, new = add_event(store, NEW_TITLES, "new")
    return new_event, old, new


def reply(*pairs):
    return {"decisions": [{"memory": str(new), "supersedes": old} for new, old in pairs]}


def snapshot(store):
    return {
        table: store.db.conn.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
        for table in ("events", "heads", "memories", "triggers")
    }


def run(store, event_id, *replies):
    client = FakeClient(list(replies))
    return consolidate_event(store, client, event_id), client


def test_the_first_event_does_not_call_the_llm_and_every_memory_is_a_new_root(store):
    event, ids = add_event(store, OLD_TITLES)
    before = snapshot(store)

    result, client = run(store, event)

    assert client.calls == []
    assert result == ConsolidationResult((), tuple(ids), 0, 0, 0, 0)
    assert snapshot(store) == before


def test_an_event_without_heads_is_a_programming_error_and_does_not_call_the_llm(store):
    add_event(store, OLD_TITLES)

    with pytest.raises(ValueError, match="event 99 has no head to consolidate"):
        run(store, 99)


def test_the_prompt_lists_new_memories_and_candidates_with_ids_titles_and_excerpts(
    store, two_events
):
    event, old, new = two_events

    _, client = run(store, event, reply())

    (call,) = client.calls
    (message,) = call["messages"]
    assert message["role"] == "user"
    expected = (
        "NEW memories:\n"
        f"[{new[0]}] The user swims 40 laps.\n    excerpts: I swim 40 laps\n"
        f"[{new[1]}] The user works at the library.\n    excerpts: working at the library\n"
        f"[{new[2]}] The user bought goggles.\n    excerpts: new goggles\n\n"
        "EXISTING memories:\n"
        f"[{old[0]}] The user swims 20 laps.\n    excerpts: I swim 20 laps\n"
        f"[{old[1]}] The user works at the bank.\n    excerpts: I work at the bank | my desk\n"
        f"[{old[2]}] The user owns a dog.\n    excerpts: a dog named Rex\n\n"
        f"{FINAL_INSTRUCTION}"
    )
    assert message["content"] == expected
    assert FINAL_INSTRUCTION == (
        "Return one decision per new memory, using the numbers in brackets as ids."
    )


def test_the_schema_restricts_ids_with_enums_built_for_the_call(store, two_events):
    event, old, new = two_events

    _, client = run(store, event, reply())

    schema = client.calls[0]["schema"]
    item = schema["properties"]["decisions"]["items"]
    assert item["properties"]["memory"] == {"type": "string", "enum": [str(i) for i in new]}
    assert item["properties"]["supersedes"] == {
        "type": "string",
        "enum": [str(i) for i in old] + [""],
    }
    assert item["required"] == ["memory", "supersedes"]
    assert item["additionalProperties"] is False


def test_siblings_are_never_candidates(store, two_events):
    event, old, new = two_events

    _, client = run(store, event, reply())

    call = client.calls[0]
    existing = call["messages"][0]["content"].split("EXISTING memories:")[1]
    supersedes_enum = call["schema"]["properties"]["decisions"]["items"]["properties"][
        "supersedes"
    ]["enum"]
    assert all(f"[{sibling}]" not in existing for sibling in new)
    assert not set(supersedes_enum) & {str(sibling) for sibling in new}


def test_a_valid_decision_supersedes_the_old_head_through_the_storage(store, two_events):
    event, old, new = two_events

    result, _ = run(store, event, reply((new[0], str(old[0])), (new[1], str(old[1]))))

    assert result.supersedes == ((old[0], new[0]), (old[1], new[1]))
    assert result.new_roots == (new[2],)
    assert (result.ignored, result.calls) == (0, 1)
    assert (result.input_tokens, result.output_tokens) == (100, 10)
    for gone, successor in result.supersedes:
        assert store.get_head(gone) is None
        assert store.get_memory(gone) is not None
        head = store.get_head(successor)
        assert (head.previous_id, head.linked_by, head.consolidated) == (gone, "ingestion", True)
    assert store.get_head(old[2]) is not None
    assert store.get_head(new[2]).previous_id is None
    assert store.get_head(new[2]).consolidated is False


def test_an_empty_supersedes_is_a_new_root_and_writes_nothing(store, two_events):
    event, old, new = two_events
    before = snapshot(store)

    result, _ = run(store, event, reply(*[(n, "") for n in new]))

    assert result.supersedes == ()
    assert result.new_roots == tuple(new)
    assert result.ignored == 0
    assert snapshot(store) == before


def test_a_memory_without_a_decision_is_a_new_root(store, two_events):
    event, old, new = two_events

    result, _ = run(store, event, {"decisions": []})

    assert (result.supersedes, result.new_roots, result.ignored) == ((), tuple(new), 0)


def test_a_sibling_chosen_by_the_llm_is_ignored_and_never_superseded(store, two_events):
    event, old, new = two_events
    before = snapshot(store)

    result, _ = run(store, event, reply((new[0], str(new[1])), (new[2], str(new[1]))))

    assert result.supersedes == ()
    assert result.ignored == 2
    assert store.get_head(new[1]) is not None
    assert store.get_memory(new[1]) is None
    assert snapshot(store) == before


def test_a_sibling_chosen_among_valid_decisions_does_not_stop_the_valid_ones(store, two_events):
    event, old, new = two_events

    result, _ = run(store, event, reply((new[0], str(new[2])), (new[1], str(old[1]))))

    assert result.supersedes == ((old[1], new[1]),)
    assert result.ignored == 1
    assert store.get_head(new[2]) is not None


def test_a_head_is_superseded_at_most_once_and_the_first_decision_wins(store, two_events):
    event, old, new = two_events

    result, _ = run(store, event, reply((new[0], str(old[0])), (new[1], str(old[0]))))

    assert result.supersedes == ((old[0], new[0]),)
    assert result.ignored == 1
    assert store.get_head(new[1]).previous_id is None
    assert store.get_head(new[0]).previous_id == old[0]


def test_a_new_memory_supersedes_at_most_one_head(store, two_events):
    event, old, new = two_events

    result, _ = run(store, event, reply((new[0], str(old[0])), (new[0], str(old[1]))))

    assert result.supersedes == ((old[0], new[0]),)
    assert result.ignored == 1
    assert store.get_head(old[1]) is not None
    assert store.get_head(new[0]).previous_id == old[0]


@pytest.mark.parametrize(
    "decision",
    [
        lambda old, new: {"memory": "999", "supersedes": str(old[0])},
        lambda old, new: {"memory": "not a number", "supersedes": ""},
        lambda old, new: {"memory": str(new[0]), "supersedes": "999"},
        lambda old, new: {"memory": str(new[0]), "supersedes": "the old title"},
        lambda old, new: {"memory": str(new[0]), "supersedes": f" {old[0]}"},
        lambda old, new: {"memory": str(new[0]), "supersedes": f"0{old[0]}"},
    ],
)
def test_an_unknown_id_is_ignored_and_counted_without_writing_anything(store, two_events, decision):
    event, old, new = two_events
    before = snapshot(store)

    result, _ = run(store, event, {"decisions": [decision(old, new)]})

    assert (result.supersedes, result.ignored) == ((), 1)
    assert result.new_roots == tuple(new)
    assert snapshot(store) == before


def test_an_old_id_that_is_no_longer_a_head_is_ignored(store, two_events):
    event, old, new = two_events
    store.exit_surface(old[0], kind="isolated")
    before = snapshot(store)

    result, _ = run(store, event, reply((new[0], str(old[0]))))

    assert (result.supersedes, result.ignored) == ((), 1)
    assert snapshot(store) == before


def test_each_supersede_is_its_own_storage_transaction(store, two_events):
    event, old, new = two_events
    calls = []
    original = store.exit_surface

    def spy(leaving, **kwargs):
        calls.append((leaving, kwargs))
        original(leaving, **kwargs)

    store.exit_surface = spy

    run(store, event, reply((new[0], str(old[0])), (new[1], str(old[1]))))

    assert calls == [
        (old[0], {"kind": "superseded", "successor": new[0], "linked_by": "ingestion"}),
        (old[1], {"kind": "superseded", "successor": new[1], "linked_by": "ingestion"}),
    ]


def test_an_llm_error_propagates_and_writes_nothing(store, two_events):
    event, _, _ = two_events
    before = snapshot(store)

    with pytest.raises(LLMError, match="down"):
        run(store, event, LLMError("down"))

    assert snapshot(store) == before


def test_a_head_superseded_by_an_earlier_event_is_not_a_candidate_for_the_next(store):
    _, first = add_event(store, [OLD_TITLES[0]], "e1")
    second_event, second = add_event(store, [NEW_TITLES[0]], "e2")
    run(store, second_event, reply((second[0], str(first[0]))))
    third_event, third = add_event(store, [("The user swims 50 laps.", ["I swim 50 laps"])], "e3")

    result, client = run(store, third_event, reply((third[0], str(first[0]))))

    existing = client.calls[0]["messages"][0]["content"].split("EXISTING memories:")[1]
    assert f"[{first[0]}]" not in existing
    assert f"[{second[0]}]" in existing
    assert (result.supersedes, result.ignored) == ((), 1)


def test_it_works_on_events_saved_by_ingest_with_a_scripted_extraction(store):
    def extraction(*memories):
        return {"memories": [{"title": t, "excerpts": list(e)} for t, e in memories]}

    first = ingest(
        store,
        FakeClient([extraction(("The user swims 20 laps.", ["swim 20 laps"]))]),
        "I swim 20 laps today.",
    )
    second = ingest(
        store,
        FakeClient([extraction(("The user swims 40 laps.", ["swim 40 laps"]))]),
        "Now I swim 40 laps today.",
    )
    old, new = first.memory_ids[0], second.memory_ids[0]

    result, _ = run(store, second.event_id, reply((new, str(old))))

    assert result.supersedes == ((old, new),)
    assert [head_id for head_id, _ in store.heads_list()] == [new]


def test_the_result_is_immutable():
    result = ConsolidationResult((), (), 0, 0, 0, 0)

    with pytest.raises(dataclasses.FrozenInstanceError):
        result.ignored = 1
