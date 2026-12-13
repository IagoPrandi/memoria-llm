"""Juiz e diagnóstico (PRD E5a, §5.6, M5a.3.1): rótulos A e B sorteados; `FakeClient`."""

import pytest

from llm_memory.evaluation.answer import FLAT, SUCCESSION
from llm_memory.evaluation.dataset import EvidenceTurn, Question
from llm_memory.evaluation.judge import LABELS, SCHEMA, SYSTEM, assignment, judge_question
from llm_memory.llm import FakeClient

TITLES = ["The user swims 40 laps.", "The user owns a dog."]


def make_question(question_id: str = "q1") -> Question:
    return Question(
        question_id=question_id,
        question="How many laps do I swim now?",
        answer="EXPECTED-ANSWER-MARKER",
        question_date="2023/07/01 (Sat) 09:00",
        abstention=False,
        events=(),
        evidence=(
            EvidenceTurn("older", "EVIDENCE-OLD-MARKER"),
            EvidenceTurn("newer", "EVIDENCE-NEW-MARKER"),
        ),
    )


def verdict_reply(label_a="current", label_b="obsolete", obsolete="no", current="yes"):
    return {
        "label_a": label_a,
        "label_b": label_b,
        "surface_has_obsolete": obsolete,
        "surface_has_current": current,
    }


def question_id_with(first: str) -> str:
    """Um `question_id` cujo sorteio põe `first` sob o rótulo A."""
    return next(f"q{n}" for n in range(200) if assignment(f"q{n}")[0] == first)


def test_the_draw_depends_only_on_the_question_id_and_uses_both_orders():
    assert assignment("q1") == assignment("q1")
    orders = {assignment(f"q{n}") for n in range(40)}
    assert orders == {(SUCCESSION, FLAT), (FLAT, SUCCESSION)}


@pytest.mark.parametrize("first", [SUCCESSION, FLAT])
def test_each_label_goes_back_to_the_condition_that_was_drawn_for_it(first):
    question_id = question_id_with(first)
    second = FLAT if first == SUCCESSION else SUCCESSION
    client = FakeClient([verdict_reply(label_a="current", label_b="wrong")])

    verdict = judge_question(
        client, make_question(question_id), {SUCCESSION: "ANS-SUC", FLAT: "ANS-FLAT"}, TITLES
    )

    assert verdict.labels == {first: "current", second: "wrong"}
    content = client.calls[0]["messages"][0]["content"]
    answer_of = {SUCCESSION: "ANS-SUC", FLAT: "ANS-FLAT"}
    assert f"Answer A: {answer_of[first]}\nAnswer B: {answer_of[second]}" in content


def test_the_judge_never_receives_the_name_of_the_condition():
    answers = {SUCCESSION: "forty", FLAT: "twenty"}
    client = FakeClient([verdict_reply()])

    judge_question(client, make_question(), answers, TITLES)

    (call,) = client.calls
    everything = call["system"] + call["messages"][0]["content"] + str(call["schema"])
    for name in (SUCCESSION, FLAT):
        assert name not in everything


def test_the_judge_gets_question_expected_answer_evidence_and_head_titles():
    client = FakeClient([verdict_reply()])

    judge_question(client, make_question(), {SUCCESSION: "a", FLAT: "b"}, TITLES)

    content = client.calls[0]["messages"][0]["content"]
    assert content.startswith(
        "Question: How many laps do I swim now?\nExpected answer: EXPECTED-ANSWER-MARKER\n\n"
        "Evidence:\n(older session) EVIDENCE-OLD-MARKER\n(newer session) EVIDENCE-NEW-MARKER\n\n"
    )
    assert content.endswith("Memories:\nThe user swims 40 laps.\nThe user owns a dog.")


def test_a_single_call_returns_the_tokens_of_that_call():
    client = FakeClient([verdict_reply()])

    verdict = judge_question(client, make_question(), {SUCCESSION: "a", FLAT: "b"}, TITLES)

    assert len(client.calls) == 1
    assert (verdict.input_tokens, verdict.output_tokens) == (100, 10)


@pytest.mark.parametrize(
    ("obsolete", "current", "expected"),
    [("yes", "no", (True, False)), ("no", "yes", (False, True)), ("yes", "yes", (True, True))],
)
def test_the_diagnostic_yes_and_no_become_booleans(obsolete, current, expected):
    client = FakeClient([verdict_reply(obsolete=obsolete, current=current)])

    verdict = judge_question(client, make_question(), {SUCCESSION: "a", FLAT: "b"}, TITLES)

    assert (verdict.surface_has_obsolete, verdict.surface_has_current) == expected


def test_the_schema_fixes_the_four_labels_and_yes_no():
    properties = SCHEMA["properties"]
    assert LABELS == ("current", "obsolete", "wrong", "abstained")
    assert properties["label_a"]["enum"] == list(LABELS)
    assert properties["label_b"]["enum"] == list(LABELS)
    assert properties["surface_has_obsolete"]["enum"] == ["yes", "no"]
    assert properties["surface_has_current"]["enum"] == ["yes", "no"]
    assert SCHEMA["additionalProperties"] is False


def test_the_prompt_has_the_refined_abstention_rule_of_finding_17():
    assert '"abstained": says it does not know and gives no value at all' in SYSTEM
    assert "lists the old and the new value without choosing one" in SYSTEM
