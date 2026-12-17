"""Juiz (PRD E5b, §5.6, M5b.3.3): rótulos A, B, C e D sorteados, `asks_for`, sem diagnóstico."""

from itertools import permutations

import pytest

from llm_memory.evaluation.answer import (
    AGENT,
    AGENT_CHECKED,
    AGENT_PLAIN,
    ALL_CONDITIONS,
    CONDITIONS,
    FLAT_DATED,
)
from llm_memory.evaluation.dataset import EvidenceTurn, Question
from llm_memory.evaluation.judge import (
    ASKS_FOR,
    LABELS,
    SCHEMA,
    SYSTEM,
    assignment,
    judge_question,
    schema_for,
    system_for,
)
from llm_memory.evaluation.run import DEFAULT_JUDGE_MODEL
from llm_memory.llm import FakeClient

ANSWERS = {
    AGENT_PLAIN: "ANS-PLAIN",
    AGENT: "ANS-AGENT",
    AGENT_CHECKED: "ANS-CHECKED",
    FLAT_DATED: "ANS-FLAT",
}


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


def verdict_reply(a="correct", b="other_version", c="wrong", d="abstained", asks_for="current"):
    return {"label_a": a, "label_b": b, "label_c": c, "label_d": d, "asks_for": asks_for}


def question_id_with(order: tuple[str, ...]) -> str:
    """Um `question_id` cujo sorteio dá exatamente a ordem `order` sob `(A, B, C, D)`."""
    return next(f"q{n}" for n in range(5000) if assignment(f"q{n}") == order)


def test_the_draw_depends_only_on_the_question_id_and_uses_every_order():
    assert assignment("q1") == assignment("q1")
    assert all(sorted(assignment(f"q{n}")) == sorted(CONDITIONS) for n in range(20))
    assert len({assignment(f"q{n}") for n in range(300)}) == 24  # as 4! permutações


@pytest.mark.parametrize("order", list(permutations(CONDITIONS)))
def test_each_label_goes_back_to_the_condition_that_was_drawn_for_it(order):
    client = FakeClient([verdict_reply(a="correct", b="other_version", c="abstained", d="wrong")])

    verdict = judge_question(client, make_question(question_id_with(order)), ANSWERS)

    first, second, third, fourth = order
    assert verdict.labels == {
        first: "correct",
        second: "other_version",
        third: "abstained",
        fourth: "wrong",
    }
    content = client.calls[0]["messages"][0]["content"]
    assert (
        f"Answer A: {ANSWERS[first]}\nAnswer B: {ANSWERS[second]}\n"
        f"Answer C: {ANSWERS[third]}\nAnswer D: {ANSWERS[fourth]}"
    ) in content


def test_the_judge_never_receives_the_name_of_the_condition():
    client = FakeClient([verdict_reply()])

    judge_question(client, make_question(), ANSWERS)

    (call,) = client.calls
    everything = call["system"] + call["messages"][0]["content"] + str(call["schema"])
    for name in CONDITIONS:
        assert name not in everything


def test_the_judge_gets_question_expected_answer_evidence_and_the_four_answers_only():
    client = FakeClient([verdict_reply()])

    judge_question(client, make_question("q1"), ANSWERS)

    content = client.calls[0]["messages"][0]["content"]
    a, b, c, d = assignment("q1")
    assert content == (
        "Question: How many laps do I swim now?\nExpected answer: EXPECTED-ANSWER-MARKER\n\n"
        "Evidence:\n(older session) EVIDENCE-OLD-MARKER\n(newer session) EVIDENCE-NEW-MARKER\n\n"
        f"Answer A: {ANSWERS[a]}\nAnswer B: {ANSWERS[b]}\n"
        f"Answer C: {ANSWERS[c]}\nAnswer D: {ANSWERS[d]}"
    )


def test_a_single_call_returns_asks_for_and_the_tokens_of_that_call():
    client = FakeClient([verdict_reply(asks_for="previous")])

    verdict = judge_question(client, make_question(), ANSWERS)

    assert len(client.calls) == 1
    assert (verdict.asks_for, verdict.input_tokens, verdict.output_tokens) == ("previous", 100, 10)
    assert not hasattr(verdict, "surface_has_obsolete")  # sem diagnóstico da `surface`


def test_the_schema_fixes_the_labels_and_asks_for_and_has_no_diagnostic():
    properties = SCHEMA["properties"]
    assert LABELS == ("correct", "other_version", "wrong", "abstained")
    assert ASKS_FOR == ("current", "previous")
    label_keys = ("label_a", "label_b", "label_c", "label_d")
    assert set(properties) == {*label_keys, "asks_for"}
    assert all(properties[key]["enum"] == list(LABELS) for key in label_keys)
    assert properties["asks_for"]["enum"] == ["current", "previous"]
    assert SCHEMA["required"] == list(properties)
    assert SCHEMA["additionalProperties"] is False


def test_the_prompt_has_the_rules_for_conflicts_hedging_and_abstention():
    assert '"abstained": says it does not know and gives no value' in SYSTEM
    assert "points out a conflict but concludes with one value is labelled by" in SYSTEM
    assert "hedges but still names one value as its answer is labelled by that value" in SYSTEM
    assert "lists both values without concluding" in SYSTEM


def test_the_abstention_rule_asks_for_no_record_of_what_the_question_asks_about():
    assert (
        "If the expected answer says the information is not available, an answer that says it "
        'has no record of what the question asks about is "abstained" (the right answer), even '
        "when it also mentions a related fact the user did share (for example a different item, "
        "place or person than the question assumes); an answer that gives a value for what the "
        'question asks about is "wrong".'
    ) in SYSTEM
    assert "says it does not know is" not in SYSTEM


def test_the_default_judge_model_is_sonnet_5_5():
    assert DEFAULT_JUDGE_MODEL == "claude-sonnet-5-5"  # D-E6-7


# --- M9.4.3: só as condições que rodaram ----------------------------------------------------


def test_with_three_answers_the_judge_labels_a_to_c_in_the_drawn_order_and_maps_them_back():
    ran = {name: ANSWERS[name] for name in (AGENT_PLAIN, AGENT, AGENT_CHECKED)}
    order = assignment("q1", tuple(ran))
    client = FakeClient(
        [{"label_a": "correct", "label_b": "wrong", "label_c": "abstained", "asks_for": "current"}]
    )

    verdict = judge_question(client, make_question(), ran)

    (call,) = client.calls
    listed = call["messages"][0]["content"].split("Evidence:")[1].split("\n\n", 1)[1]
    assert listed == "\n".join(
        f"Answer {letter}: {ran[condition]}" for letter, condition in zip("ABC", order, strict=True)
    )
    assert verdict.labels == dict(zip(order, ("correct", "wrong", "abstained"), strict=True))
    assert FLAT_DATED not in verdict.labels
    assert list(call["schema"]["properties"]) == ["label_a", "label_b", "label_c", "asks_for"]
    assert call["schema"]["required"] == list(call["schema"]["properties"])


def test_the_draw_of_the_conditions_that_ran_depends_only_on_the_question_id_and_those_conditions():
    ran = (AGENT_PLAIN, AGENT, AGENT_CHECKED)

    assert assignment("q1", ran) == assignment("q1", ran)
    assert all(sorted(assignment(f"q{n}", ran)) == sorted(ran) for n in range(20))
    assert len({assignment(f"q{n}", ran) for n in range(200)}) == 6  # as 3! permutações
    assert assignment("q1") == assignment("q1", CONDITIONS)  # com as quatro, o sorteio da E8


def test_the_judge_text_changes_only_in_the_number_of_answers():
    four = "four candidate answers A, B, C and D"
    assert four in SYSTEM
    for count, phrase in (
        (1, "one candidate answer A"),
        (2, "two candidate answers A and B"),
        (3, "three candidate answers A, B and C"),
        (4, four),
    ):
        assert system_for(count) == SYSTEM.replace(four, phrase)
    assert schema_for(4) == SCHEMA


@pytest.mark.parametrize("answers", [{}, {"succession": "x"}, {AGENT: "x", "succession": "y"}])
def test_answers_with_no_or_unknown_condition_are_refused_before_any_call(answers):
    client = FakeClient([])

    with pytest.raises(ValueError, match="one to seven known conditions"):
        judge_question(client, make_question(), answers)

    assert client.calls == []


def test_the_judge_labels_up_to_seven_answers_with_the_scale_conditions_and_rag():
    ran = {name: ANSWERS.get(name, name.upper()) for name in ALL_CONDITIONS}
    order = assignment("q1", ALL_CONDITIONS)
    labels = ["correct", "wrong", "abstained", "other_version", "correct", "wrong", "correct"]
    client = FakeClient(
        [
            {
                **{
                    f"label_{letter}": label
                    for letter, label in zip("abcdefg", labels, strict=True)
                },
                "asks_for": "current",
            }
        ]
    )

    verdict = judge_question(client, make_question(), ran)

    (call,) = client.calls
    assert "seven candidate answers A, B, C, D, E, F and G" in call["system"]
    assert list(call["schema"]["properties"]) == [f"label_{c}" for c in "abcdefg"] + ["asks_for"]
    assert verdict.labels == dict(zip(order, labels, strict=True))
    assert sorted(order) == sorted(ALL_CONDITIONS)
