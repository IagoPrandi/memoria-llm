"""Leitor da E5a (PRD E5a, §5.5, M5a.3.1): contextos das duas condições; `FakeClient`."""

import re

import pytest

from llm_memory.evaluation.answer import (
    CONDITIONS,
    FLAT,
    SCHEMA,
    SUCCESSION,
    SYSTEM,
    answer_question,
    build_context,
)
from llm_memory.evaluation.dataset import EvidenceTurn, Question
from llm_memory.llm import FakeClient
from llm_memory.storage import Layout, Store

RECEIVED = "2026-01-01T00:00:00Z"
OCCURRED = "2023-05-02T07:15:00"
EVENTS = [
    [
        ("The user swims 20 laps.", ["I swim 20 laps"]),
        ("The user owns a dog.", ["a dog named Rex"]),
    ],
    [("The user swims 40 laps.", ["I swim 40 laps", "forty now"])],
    [("The user bought goggles.", ["new goggles"])],
]


@pytest.fixture
def store(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as opened:
        yield opened


@pytest.fixture
def succession_store(store):
    """`memory` 1 e 2 (event 1), 3 (event 2) e 4 (event 3); a 1 é superada pela 3."""
    for memories in EVENTS:
        text = ". ".join(excerpt for _, excerpts in memories for excerpt in excerpts)
        store.add_event_with_heads(text, OCCURRED, "s", RECEIVED, memories)
    store.exit_surface(1, kind="superseded", successor=3, linked_by="ingestion")
    return store


def ids_of(context: str) -> list[int]:
    return [int(found) for found in re.findall(r"^\[(\d+)\]", context, flags=re.MULTILINE)]


def make_question() -> Question:
    return Question(
        question_id="q1",
        question="How many laps do I swim now?",
        answer="EXPECTED-ANSWER-MARKER",
        question_date="2023/07/01 (Sat) 09:00",
        abstention=False,
        events=(),
        evidence=(EvidenceTurn("older", "EVIDENCE-OLD-MARKER"),),
    )


def test_both_conditions_get_the_same_memories_and_only_succession_omits_the_superseded(
    succession_store,
):
    succession = ids_of(build_context(succession_store, SUCCESSION, [1]))
    flat = ids_of(build_context(succession_store, FLAT, [1]))

    assert succession == [2, 3, 4]  # só os `head`s
    assert flat == [1, 2, 3, 4]  # os mesmos `head`s mais a superada
    assert set(succession) < set(flat)
    assert set(flat) - set(succession) == {1}


def test_contexts_are_in_ascending_id_order_with_the_superseded_in_its_place(succession_store):
    flat = ids_of(build_context(succession_store, FLAT, [1]))

    assert flat == sorted(flat)
    assert flat.index(1) < flat.index(2)  # a superada não vai para o fim


def test_each_memory_carries_its_title_and_excerpts_and_no_date(succession_store):
    flat = build_context(succession_store, FLAT, [1])

    assert "[1] The user swims 20 laps.\n    excerpts: I swim 20 laps" in flat
    assert "[3] The user swims 40 laps.\n    excerpts: I swim 40 laps | forty now" in flat
    for date_fragment in ("2023", "2026", "T07:15", RECEIVED):
        assert date_fragment not in flat


def test_succession_ignores_the_superseded_ids_it_is_given(succession_store):
    assert ids_of(build_context(succession_store, SUCCESSION, [1])) == ids_of(
        build_context(succession_store, SUCCESSION, [])
    )


def test_flat_without_superseded_memories_is_the_heads(succession_store):
    assert ids_of(build_context(succession_store, FLAT, [])) == [2, 3, 4]


def test_an_unknown_condition_is_refused(succession_store):
    with pytest.raises(ValueError, match="unknown condition 'dated'"):
        build_context(succession_store, "dated", [])


@pytest.mark.parametrize("memory_id", [3, 99])  # um `head` e um `id` que não existe
def test_flat_refuses_an_id_that_is_not_a_superseded_memory(succession_store, memory_id):
    with pytest.raises(ValueError, match=f"memory {memory_id} is not a memory outside the surface"):
        build_context(succession_store, FLAT, [memory_id])


def test_the_reader_gets_the_date_the_memories_and_the_question_and_never_the_evidence(
    succession_store,
):
    client = FakeClient([{"answer": "40 laps."}])
    context = build_context(succession_store, SUCCESSION, [1])

    answer = answer_question(client, make_question(), context)

    assert (answer.text, answer.input_tokens, answer.output_tokens) == ("40 laps.", 100, 10)
    (call,) = client.calls
    (message,) = call["messages"]
    assert message["role"] == "user"
    assert message["content"] == (
        f"Today is 2023/07/01 (Sat) 09:00.\n\nMemories:\n{context}\n\n"
        "Question: How many laps do I swim now?"
    )
    everything = call["system"] + message["content"]
    assert "EVIDENCE-OLD-MARKER" not in everything
    assert "EXPECTED-ANSWER-MARKER" not in everything


def test_the_reader_asks_for_a_short_answer_in_the_json_schema(succession_store):
    client = FakeClient([{"answer": "x"}])

    answer_question(client, make_question(), "[1] t")

    assert client.calls[0]["system"] == SYSTEM
    assert client.calls[0]["schema"] == SCHEMA
    assert SCHEMA["properties"] == {"answer": {"type": "string"}}
    assert SCHEMA["required"] == ["answer"]
    assert CONDITIONS == (SUCCESSION, FLAT)


def test_flat_with_the_merged_and_isolated_memories_has_every_memory_once(store):
    """1 superada pela 2; 3 é `isolated` (tardia da 1); 4 é `merged` na 2: nenhuma fica de fora."""
    for n in range(1, 5):
        store.add_event_with_heads(
            f"fact x{n}", OCCURRED, "s", RECEIVED, [(f"Title {n}.", [f"x{n}"])]
        )
    kwargs = {"linked_by": "ingestion", "model": "m", "decided_at": RECEIVED}
    store.record_new_root(1, **kwargs)
    store.record_supersede(2, 1, **kwargs)
    store.record_late_event(3, 1, **kwargs)
    store.record_merge(4, 2, **kwargs)

    assert ids_of(build_context(store, SUCCESSION, [])) == [2]
    assert ids_of(build_context(store, FLAT, [1, 3, 4])) == [1, 2, 3, 4]
