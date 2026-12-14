"""Distratores do `_s` (E6, M6.4, §5.5, D-E6-8): carregamento, sorteio e erros de entrada."""

import hashlib
import json
import random

import pytest

from llm_memory.evaluation.dataset import (
    DatasetError,
    SessionEvent,
    distractor_rng,
    load_distractors,
)

# id -> (data, falas); `old` e `new` são a evidência; `d4` só tem fala do assistente
SESSIONS = {
    "old": ("2023/05/02 (Tue) 07:15", ["I swim 20 laps at the pool."]),
    "new": ("2023/06/20 (Tue) 18:30", ["I swim 40 laps at the pool now."]),
    "d1": ("2023/06/25 (Sun) 10:00", ["I play chess on Sundays."]),
    "d2": ("2023/01/10 (Tue) 08:00", ["I repaint the garage."]),
    "d3": ("2023/03/15 (Wed) 09:30", ["I adopted a cat."]),
    "d4": ("2023/04/01 (Sat) 12:00", []),
    "d5": ("2023/05/02 (Tue) 07:15", ["I bake bread on Fridays."]),  # mesma data de `old`
    "d6": ("2023/08/01 (Tue) 20:00", ["I learn the cello."]),
}
CANDIDATES = {"d1", "d2", "d3", "d5", "d6"}


def haystack_record(question_id="q1", sessions=SESSIONS, evidence=("old", "new")):
    return {
        "question_id": question_id,
        "question_type": "knowledge-update",
        "haystack_session_ids": list(sessions),
        "haystack_dates": [date for date, _ in sessions.values()],
        "haystack_sessions": [
            [
                *[{"role": "user", "content": text} for text in texts],
                {"role": "assistant", "content": "ASSISTANT-MARKER"},
            ]
            for _, texts in sessions.values()
        ],
        "answer_session_ids": list(evidence),
    }


def write_haystack(tmp_path, *records):
    path = tmp_path / "haystack_s.json"
    path.write_text(json.dumps(list(records or [haystack_record()])), "utf-8", newline="\n")
    return path


def sources(events) -> set[str]:
    return {event.source.removeprefix("longmemeval:") for event in events}


# --- sorteio -------------------------------------------------------------------------------


def test_the_same_question_and_the_same_n_draw_the_same_sessions(tmp_path):
    path = write_haystack(tmp_path)

    first = load_distractors(path, ["q1"], 3).distractors["q1"]
    second = load_distractors(path, ["q1"], 3).distractors["q1"]

    assert first == second
    assert len(first) == 3


def test_the_draw_depends_on_the_question_id_and_not_on_the_judge_seed():
    assert distractor_rng("q1").random() == random.Random("q1:distractors").random()
    assert distractor_rng("q1").random() != random.Random("q1").random()
    drawn = {
        frozenset(random.Random(f"q{n}:distractors").sample(sorted(CANDIDATES), 2))
        for n in range(30)
    }
    assert len(drawn) > 1


def test_no_evidence_session_and_no_session_without_user_turn_is_ever_a_distractor(tmp_path):
    path = write_haystack(tmp_path)

    drawn = load_distractors(path, ["q1"], len(CANDIDATES)).distractors["q1"]

    assert sources(drawn) == CANDIDATES
    assert not sources(drawn) & {"old", "new", "d4"}


def test_a_distractor_keeps_only_the_user_turns_and_uses_the_iso_date_and_source(tmp_path):
    path = write_haystack(tmp_path)

    drawn = load_distractors(path, ["q1"], 5).distractors["q1"]

    assert SessionEvent("I adopted a cat.", "2023-03-15T09:30:00", "longmemeval:d3") in drawn
    assert all("ASSISTANT-MARKER" not in event.text for event in drawn)


def test_the_distractors_come_back_in_date_order(tmp_path):
    path = write_haystack(tmp_path)

    drawn = load_distractors(path, ["q1"], 5).distractors["q1"]

    assert [event.occurred_at for event in drawn] == sorted(event.occurred_at for event in drawn)
    assert [event.source for event in drawn][0] == "longmemeval:d2"


def test_the_haystack_hash_is_the_file_hash_and_only_selected_questions_are_read(tmp_path):
    broken = {"question_id": "other", "haystack_dates": "not a list"}
    path = write_haystack(tmp_path, haystack_record(), broken)

    haystack = load_distractors(path, ["q1"], 2)

    assert haystack.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert set(haystack.distractors) == {"q1"}


def test_a_question_missing_from_the_haystack_is_refused_with_its_id(tmp_path):
    path = write_haystack(tmp_path)

    with pytest.raises(DatasetError, match="not found in the haystack file: q9"):
        load_distractors(path, ["q1", "q9"], 1)


def test_fewer_candidates_than_n_is_refused_with_the_counts(tmp_path):
    path = write_haystack(tmp_path)

    with pytest.raises(DatasetError, match="5 candidate distractor sessions; 6 are needed"):
        load_distractors(path, ["q1"], 6)


def test_a_haystack_record_without_the_expected_keys_is_refused(tmp_path):
    record = haystack_record()
    del record["answer_session_ids"]

    with pytest.raises(DatasetError, match="lacks the keys: answer_session_ids"):
        load_distractors(write_haystack(tmp_path, record), ["q1"], 1)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.update(haystack_dates=r["haystack_dates"][:-1]),
        lambda r: r.update(haystack_sessions="x"),
        lambda r: r.update(haystack_sessions=[[{"role": "user"}]] * 8),
        lambda r: r.update(haystack_dates=["2023-05-02"] * 8),
    ],
)
def test_a_malformed_haystack_record_is_refused(tmp_path, mutate):
    record = haystack_record()
    mutate(record)

    with pytest.raises(DatasetError):
        load_distractors(write_haystack(tmp_path, record), ["q1"], 1)


@pytest.mark.parametrize("content", [b"\xff\xfe", b"{not json", b'{"a": 1}'])
def test_a_haystack_file_that_is_not_a_json_list_is_refused(tmp_path, content):
    path = tmp_path / "haystack_s.json"
    path.write_bytes(content)

    with pytest.raises(DatasetError):
        load_distractors(path, ["q1"], 1)
