"""Conjunto do LongMemEval (PRD E5a, §5.3; PRD E5b, §5.3, M5b.3.1), com um arquivo pequeno."""

import dataclasses
import hashlib
import json
from pathlib import Path

import pytest

from llm_memory.evaluation.dataset import (
    DatasetError,
    EvidenceTurn,
    SessionEvent,
    iso_date,
    load_dataset,
    session_text,
)

SMALL = Path(__file__).parent / "data" / "longmemeval_small.json"
SENTINEL = "sentinel-content-must-not-appear"


def record(question_id, *, kind="knowledge-update"):
    return {
        "question_id": question_id,
        "question_type": kind,
        "question": "q?",
        "answer": "a",
        "question_date": "2023/07/01 (Sat) 09:00",
        "haystack_dates": ["2023/05/02 (Tue) 07:15"],
        "haystack_session_ids": [f"s_{question_id}"],
        "haystack_sessions": [[{"role": "user", "content": f"fact {question_id}"}]],
        "answer_session_ids": [f"s_{question_id}"],
    }


def by_id(dataset, *question_ids):
    found = {question.question_id: question for question in dataset.questions}
    return [found[question_id] for question_id in question_ids]


def write(tmp_path, records):
    path = tmp_path / "dataset.json"
    path.write_text(json.dumps(records), encoding="utf-8", newline="\n")
    return path


def test_the_default_selection_is_the_first_18_without_abstention_and_the_first_2_abstentions(
    tmp_path,
):
    """A seleção da D-E5a-3 é dado do `Dataset` (`default_ids`); `questions` guarda só as da
    seleção e as pedidas (M9.4.1)."""
    records = [record("other-1", kind="multi-session")]
    records += [record(f"ku-{n:02d}") for n in range(1, 11)]
    records += [record("ku-a1_abs"), record("other-2", kind="temporal-reasoning")]
    records += [record(f"ku-{n:02d}") for n in range(11, 26)]
    records += [record("ku-a2_abs"), record("ku-a3_abs")]

    path = write(tmp_path, records)

    dataset = load_dataset(path, question_ids=("ku-a3_abs", "other-2", "ku-20"))

    assert dataset.default_ids == (*(f"ku-{n:02d}" for n in range(1, 19)), "ku-a1_abs", "ku-a2_abs")
    ids = [question.question_id for question in dataset.questions]
    # Na ordem do arquivo: a seleção padrão mais as pedidas, de qualquer tipo; as demais não ficam.
    assert ids == (
        [f"ku-{n:02d}" for n in range(1, 11)]
        + ["ku-a1_abs", "other-2"]
        + [f"ku-{n:02d}" for n in range(11, 19)]
        + ["ku-20", "ku-a2_abs", "ku-a3_abs"]
    )
    assert {q.question_id: q.abstention for q in dataset.questions}["ku-a3_abs"] is True
    # Sem pedidas, só a seleção padrão; uma pergunta pedida que não existe simplesmente não vem.
    only_default = load_dataset(path, question_ids=("missing",))
    assert {q.question_id for q in only_default.questions} == set(dataset.default_ids)


def test_the_selection_parameters_set_the_default_ids_and_the_requested_question_is_kept():
    dataset = load_dataset(SMALL, answerable=2, abstention=1, question_ids=("ms-0001",))

    assert dataset.default_ids == ("ku-0001", "ku-0003", "ku-0002_abs")
    assert [q.question_id for q in dataset.questions] == [
        "ku-0001",
        "ms-0001",  # outro tipo: pedida, fora do padrão
        "ku-0002_abs",
        "ku-0003",
    ]


def test_the_sha256_is_the_hash_of_the_file_bytes():
    dataset = load_dataset(SMALL, answerable=2, abstention=1)

    assert dataset.sha256 == hashlib.sha256(SMALL.read_bytes()).hexdigest()


def test_events_hold_only_the_user_turns_in_date_order_with_source_and_occurred_at():
    dataset = load_dataset(SMALL, answerable=2, abstention=1)
    swim, work = by_id(dataset, "ku-0001", "ku-0003")

    # O arquivo traz a sessão nova antes da antiga: o código ordena pelas datas.
    assert swim.events == (
        SessionEvent(
            "I swim 20 laps at the pool.", "2023-05-02T07:15:00", "longmemeval:answer_ku1_old"
        ),
        SessionEvent(
            "I swim 40 laps at the pool now.\n\nI also bought new goggles.",
            "2023-06-20T18:30:00",
            "longmemeval:answer_ku1_new",
        ),
    )
    assert work.events[0].text == "I work at the bank.\n\nMy desk is near the window."
    assert "Banks keep busy hours" not in work.events[0].text
    assert work.events[1].occurred_at == "2023-08-20T20:05:00"


def test_events_keep_the_file_order_for_equal_dates(tmp_path):
    item = record("ku-1")
    item["haystack_dates"] = ["2023/05/02 (Tue) 07:15", "2023/05/02 (Tue) 07:15"]
    item["haystack_session_ids"] = ["first", "second"]
    item["haystack_sessions"] = [
        [{"role": "user", "content": "one"}],
        [{"role": "user", "content": "two"}],
    ]

    dataset = load_dataset(write(tmp_path, [item]), answerable=1, abstention=0)

    assert [e.source for e in dataset.questions[0].events] == [
        "longmemeval:first",
        "longmemeval:second",
    ]


def test_evidence_is_the_has_answer_turns_marked_older_or_newer():
    dataset = load_dataset(SMALL, answerable=2, abstention=1)
    swim, work, abstained = by_id(dataset, "ku-0001", "ku-0003", "ku-0002_abs")

    assert swim.evidence == (
        EvidenceTurn("older", "I swim 20 laps at the pool."),
        EvidenceTurn("newer", "I swim 40 laps at the pool now."),
    )
    assert [turn.session for turn in work.evidence] == ["older", "newer"]
    assert work.evidence[0].text == "My desk is near the window."
    assert abstained.evidence[1].text == "Rex loves the café near my home."


def test_a_question_carries_its_fields_and_stringifies_numeric_answers():
    swim = load_dataset(SMALL, answerable=2, abstention=1).questions[0]

    assert (swim.question, swim.answer, swim.question_date) == (
        "How many laps do I swim now?",
        "40",
        "2023/07/01 (Sat) 09:00",
    )


def test_a_question_carries_the_question_type_of_the_record():
    questions = load_dataset(SMALL, answerable=2, abstention=1).questions

    assert {question.question_type for question in questions} == {"knowledge-update"}


def test_questions_are_immutable():
    dataset = load_dataset(SMALL, answerable=2, abstention=1)

    with pytest.raises(dataclasses.FrozenInstanceError):
        dataset.questions[0].answer = "x"
    with pytest.raises(dataclasses.FrozenInstanceError):
        dataset.sha256 = "x"
    assert isinstance(dataset.questions, tuple)
    assert isinstance(dataset.questions[0].events, tuple)


def test_session_text_joins_only_user_turns_with_a_blank_line():
    turns = [
        {"role": "user", "content": "a"},
        {"role": "assistant", "content": "x"},
        {"role": "user", "content": "b"},
    ]

    assert session_text(turns) == "a\n\nb"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2023/05/25 (Thu) 20:21", "2023-05-25T20:21:00"),
        ("2024/02/29 (Thu) 00:00", "2024-02-29T00:00:00"),
    ],
)
def test_iso_date_converts_the_file_format(value, expected):
    assert iso_date(value) == expected


@pytest.mark.parametrize("value", ["2023-05-25T20:21:00", "2023/05/25 20:21", "", 5, None])
def test_iso_date_refuses_another_format(value):
    with pytest.raises(DatasetError, match="does not have the format"):
        iso_date(value)


def test_iso_date_refuses_an_impossible_calendar_date():
    with pytest.raises(DatasetError, match="not a valid calendar date"):
        iso_date("2023/02/30 (Thu) 20:21")


@pytest.mark.parametrize(
    "key",
    [
        "question_id",
        "question",
        "answer",
        "question_date",
        "haystack_dates",
        "haystack_sessions",
        "haystack_session_ids",
    ],
)
def test_a_record_without_an_expected_key_is_refused_naming_the_key(tmp_path, key):
    item = record("ku-1")
    del item[key]

    with pytest.raises(DatasetError, match=f"record 1 lacks the keys: {key}"):
        load_dataset(write(tmp_path, [item]), answerable=1, abstention=0)


def test_a_record_without_question_type_is_refused(tmp_path):
    item = record("ku-1")
    del item["question_type"]

    with pytest.raises(DatasetError, match="record 1 has no question_type"):
        load_dataset(write(tmp_path, [item]))


def test_a_record_of_another_type_outside_the_format_is_a_dataset_error(tmp_path):
    records = [{"question_type": "multi-session"}, record("ku-1")]

    with pytest.raises(DatasetError, match="record 1 lacks the keys"):
        load_dataset(write(tmp_path, records), answerable=1, abstention=0)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda item: item.update(question_id=7),
        lambda item: item.update(question_type=["knowledge-update"]),
        lambda item: item.update(question_type=""),
        lambda item: item.update(haystack_dates="2023/05/02 (Tue) 07:15"),
        lambda item: item.update(haystack_dates=[]),
        lambda item: item.update(haystack_session_ids=["a", "b"]),
        lambda item: item.update(haystack_sessions=[["not a turn"]]),
        lambda item: item.update(haystack_sessions=[[{"role": "user"}]]),
        lambda item: item.update(haystack_sessions=[[{"role": "assistant", "content": "x"}]]),
        lambda item: item.update(haystack_dates=["yesterday"]),
    ],
)
def test_a_malformed_record_is_refused_without_quoting_its_content(tmp_path, mutate):
    item = record("ku-1")
    item["question"] = SENTINEL
    item["haystack_sessions"][0][0]["content"] = SENTINEL
    mutate(item)

    with pytest.raises(DatasetError, match="record 1") as caught:
        load_dataset(write(tmp_path, [item]), answerable=1, abstention=0)

    assert SENTINEL not in str(caught.value)


def test_a_file_that_is_not_json_is_refused(tmp_path):
    path = tmp_path / "bad.json"
    path.write_bytes(b"{not json")

    with pytest.raises(DatasetError, match="not valid UTF-8 JSON"):
        load_dataset(path)


def test_a_file_that_is_not_utf8_is_refused(tmp_path):
    path = tmp_path / "bad.json"
    path.write_bytes(b"\xff\xfe[]")

    with pytest.raises(DatasetError, match="not valid UTF-8 JSON"):
        load_dataset(path)


def test_a_file_that_is_not_a_list_is_refused(tmp_path):
    with pytest.raises(DatasetError, match="must hold a JSON list"):
        load_dataset(write(tmp_path, {"question_id": "x"}))


def test_a_file_with_too_few_questions_is_refused_with_the_counts(tmp_path):
    records = [record(f"ku-{n}") for n in range(3)] + [record("ku-a_abs")]

    with pytest.raises(DatasetError, match="3 knowledge-update questions without abstention"):
        load_dataset(write(tmp_path, records))
    with pytest.raises(DatasetError, match="1 with abstention; 1 and 2 are needed"):
        load_dataset(write(tmp_path, records), answerable=1, abstention=2)
