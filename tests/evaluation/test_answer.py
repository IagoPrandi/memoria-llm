"""Leitor (PRD E5b, §5.6, M5b.3.2): contextos de `succession` e `flat_dated`; `FakeClient`."""

import re

import pytest

from llm_memory.evaluation.answer import (
    AGENT,
    AGENT_CHECKED,
    CONDITIONS,
    FLAT_DATED,
    SCHEMA,
    SUCCESSION,
    SYSTEM,
    SYSTEM_FLAT_DATED,
    answer_question,
    build_context,
)
from llm_memory.evaluation.dataset import EvidenceTurn, Question
from llm_memory.llm import FakeClient
from llm_memory.storage import Layout, Store

RECEIVED = "2026-01-01T00:00:00Z"
OCCURRED = "2023-05-02T07:15:00"
# Datas dos três `event`s: o 3º é anterior ao 2º, para a ordem de data diferir da de `id`.
DATES = ["2023-05-02T07:15:00", "2023-06-20T18:30:00", "2023-06-01T09:00:00"]
EVENTS = [
    [
        ("The user swims 20 laps.", "d", ["I swim 20 laps"]),
        ("The user owns a dog.", "d", ["a dog named Rex"]),
    ],
    [("The user swims 40 laps.", "d", ["I swim 40 laps", "forty now"])],
    [("The user bought goggles.", "d", ["new goggles"])],
]


@pytest.fixture
def store(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as opened:
        yield opened


@pytest.fixture
def succession_store(store):
    """`memory` 1 e 2 (event 1), 3 (event 2) e 4 (event 3); a 1 é superada pela 3."""
    for memories, occurred_at in zip(EVENTS, DATES, strict=True):
        text = ". ".join(excerpt for _, _, excerpts in memories for excerpt in excerpts)
        store.add_event_with_heads(text, occurred_at, "s", RECEIVED, memories)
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


def test_both_contexts_share_the_heads_and_only_flat_dated_adds_the_superseded(succession_store):
    succession = ids_of(build_context(succession_store, SUCCESSION, [1]))
    flat_dated = ids_of(build_context(succession_store, FLAT_DATED, [1]))

    assert succession == [2, 3, 4]  # só os `head`s, por `id`
    assert set(flat_dated) - set(succession) == {1}
    assert sorted(flat_dated) == [1, 2, 3, 4]  # cada `memory` uma vez


def test_flat_dated_has_the_date_of_each_event_in_date_then_id_order(succession_store):
    flat_dated = build_context(succession_store, FLAT_DATED, [1])

    # 1 e 2 são do 1º `event` (mesma data: por `id`); a 4 (jun/01) vem antes da 3 (jun/20).
    assert ids_of(flat_dated) == [1, 2, 4, 3]
    assert "[1] (2023-05-02) The user swims 20 laps.\n    excerpts: I swim 20 laps" in flat_dated
    assert (
        "[3] (2023-06-20) The user swims 40 laps.\n    excerpts: I swim 40 laps | forty now"
        in flat_dated
    )
    assert "T07:15" not in flat_dated  # só a data, sem a hora


def test_succession_has_no_dates_and_ignores_the_superseded_ids_it_is_given(succession_store):
    succession = build_context(succession_store, SUCCESSION, [1])

    assert succession == build_context(succession_store, SUCCESSION, [])
    assert "[3] The user swims 40 laps.\n    excerpts: I swim 40 laps | forty now" in succession
    assert "2023" not in succession


def test_flat_dated_without_superseded_memories_is_the_heads(succession_store):
    assert ids_of(build_context(succession_store, FLAT_DATED, [])) == [2, 4, 3]


# as condições do `agent` não têm contexto de texto
@pytest.mark.parametrize("condition", ["dated", AGENT, AGENT_CHECKED])
def test_an_unknown_condition_is_refused(succession_store, condition):
    with pytest.raises(ValueError, match=f"unknown condition '{condition}'"):
        build_context(succession_store, condition, [])


@pytest.mark.parametrize("memory_id", [3, 99])  # um `head` e um `id` que não existe
def test_flat_dated_refuses_an_id_that_is_not_a_superseded_memory(succession_store, memory_id):
    with pytest.raises(ValueError, match=f"memory {memory_id} is not a memory outside the surface"):
        build_context(succession_store, FLAT_DATED, [memory_id])


def test_flat_dated_refuses_an_event_without_occurred_at(store):
    store.add_event_with_heads("fact x", None, "s", RECEIVED, [("Title.", "d", ["x"])])

    with pytest.raises(ValueError, match="event 1 of memory 1 has no occurred_at"):
        build_context(store, FLAT_DATED, [])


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
    assert CONDITIONS == (SUCCESSION, AGENT, AGENT_CHECKED, FLAT_DATED)


def test_the_flat_dated_system_prompt_adds_that_recent_memories_prevail(succession_store):
    client = FakeClient([{"answer": "x"}])

    answer_question(client, make_question(), "[1] t", SYSTEM_FLAT_DATED)

    assert client.calls[0]["system"] == SYSTEM + (
        " When memories contradict each other, the more recent ones prevail."
    )


def test_flat_dated_with_the_merged_and_isolated_memories_has_every_memory_once(store):
    """1 superada pela 2; 3 é `isolated` (tardia da 1); 4 é `merged` na 2: nenhuma fica de fora."""
    for n, day in enumerate(("01", "05", "09", "03"), start=1):
        store.add_event_with_heads(
            f"fact x{n}",
            f"2023-05-{day}T10:00:00",
            "s",
            RECEIVED,
            [(f"Title {n}.", "d", [f"x{n}"])],
        )
    kwargs = {"linked_by": "ingestion", "model": "m", "decided_at": RECEIVED}
    store.record_new_root(1, **kwargs)
    store.record_supersede(2, 1, **kwargs)
    store.record_late_event(3, 1, **kwargs)
    store.record_merge(4, 2, **kwargs)

    assert ids_of(build_context(store, SUCCESSION, [])) == [2]
    flat_dated = build_context(store, FLAT_DATED, [1, 3, 4])
    assert ids_of(flat_dated) == [1, 4, 2, 3]  # por data: 01 (a 1), 03 (a 4), 05 (a 2), 09 (a 3)
    # A data é a do `event` que criou a `memory`, não a de um `event` que se ligou depois.
    assert "[1] (2023-05-01) Title 1." in flat_dated
