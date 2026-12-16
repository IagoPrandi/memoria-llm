"""Conjunto em escala (PRD E9, M9.4.1, M9.4.2, M9.4.5; §5.5): leitura por partes, sessões inteiras e
amostra de sessões, com arquivos sintéticos pequenos."""

import hashlib
import json
import time
import tracemalloc

import pytest

from llm_memory.evaluation import dataset as dataset_module
from llm_memory.evaluation.dataset import (
    DatasetError,
    EvidenceTurn,
    full_session_text,
    load_dataset,
)

SENTINEL = "sentinel-content-must-not-appear"


def scale_record(
    question_id="ku-1", *, sessions=12, evidence=("s3", "s9"), kind="knowledge-update"
):
    """Registro com `sessions` sessões `s0`, `s1`, …: a sessão `sN` é do dia `N + 1` do mês, e o
    arquivo as traz de trás para frente (a ordem de data difere da do arquivo)."""
    ids = [f"s{n}" for n in range(sessions)]
    turns = {
        session_id: [
            {"role": "user", "content": f"user said {session_id}", "has_answer": False},
            {"role": "assistant", "content": f"assistant said {session_id}"},
        ]
        for session_id in ids
    }
    for session_id in evidence:
        turns[session_id][0]["has_answer"] = True
    order = list(reversed(range(sessions)))
    return {
        "question_id": question_id,
        "question_type": kind,
        "question": "q?",
        "answer": "a",
        "question_date": "2023/07/01 (Sat) 09:00",
        "haystack_dates": [f"2023/{5 + n // 28:02d}/{n % 28 + 1:02d} (Mon) 10:00" for n in order],
        "haystack_session_ids": [ids[n] for n in order],
        "haystack_sessions": [turns[ids[n]] for n in order],
        "answer_session_ids": list(evidence),
    }


def write(tmp_path, records, name="dataset.json"):
    path = tmp_path / name
    path.write_text(json.dumps(records), encoding="utf-8", newline="\n")
    return path


def load_one(tmp_path, record, **kwargs):
    dataset = load_dataset(write(tmp_path, [record]), answerable=1, abstention=0, **kwargs)
    return dataset.questions[0]


def sources(question):
    return [event.source.removeprefix("longmemeval:") for event in question.events]


# --- M9.4.1: leitura por partes ------------------------------------------------------------


@pytest.mark.parametrize("block", [1, 7, 4096])
def test_reading_in_small_blocks_gives_the_same_dataset_and_sha256(tmp_path, monkeypatch, block):
    first = scale_record("ku-1")
    first["question"] = "Qual é o café da manhã? ☕ 日本語"  # multibyte, cortado entre blocos
    path = write(tmp_path, [first, scale_record("ku-2"), scale_record("ku-3_abs")])
    expected = load_dataset(path, answerable=2, abstention=1)

    monkeypatch.setattr(dataset_module, "READ_CHUNK", block)
    chunked = load_dataset(path, answerable=2, abstention=1)

    assert chunked == expected
    assert chunked.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert chunked.questions[0].question == first["question"]


def test_the_sha256_covers_the_whole_file_even_after_the_last_record(tmp_path, monkeypatch):
    path = write(tmp_path, [scale_record("ku-1")])
    path.write_bytes(path.read_bytes() + b" \n" * 5000)  # só espaços depois da lista
    monkeypatch.setattr(dataset_module, "READ_CHUNK", 64)

    dataset = load_dataset(path, answerable=1, abstention=0)

    assert dataset.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()


GOOD = json.dumps(scale_record("ku-1")).encode()


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"[",
        b"[" + GOOD[:-1],  # truncado
        b"[" + GOOD + b",]",  # vírgula sem registro
        b"[" + GOOD + b" " + GOOD + b"]",  # falta a vírgula
        b"[" + GOOD + b"] x",  # conteúdo depois da lista
        b"[{not json}]",
        b"{not json",
        b"\xef\xbb\xbf[]",  # BOM
        b"[\xff]",
    ],
)
@pytest.mark.parametrize("block", [1, 4096])
def test_a_file_that_is_not_valid_json_is_refused_in_any_block_size(
    tmp_path, monkeypatch, content, block
):
    path = tmp_path / "bad.json"
    path.write_bytes(content)
    monkeypatch.setattr(dataset_module, "READ_CHUNK", block)

    with pytest.raises(DatasetError, match="not valid UTF-8 JSON"):
        load_dataset(path)


def test_a_valid_json_that_is_not_a_list_is_refused_as_such_in_small_blocks(tmp_path, monkeypatch):
    monkeypatch.setattr(dataset_module, "READ_CHUNK", 3)

    with pytest.raises(DatasetError, match="must hold a JSON list"):
        load_dataset(write(tmp_path, {"question_id": "x"}))


def test_a_record_above_the_size_limit_is_refused_instead_of_filling_the_memory(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(dataset_module, "READ_CHUNK", 16)
    monkeypatch.setattr(dataset_module, "MAX_RECORD", 200)

    with pytest.raises(DatasetError, match="record is above 200 characters"):
        load_dataset(write(tmp_path, [scale_record("ku-1")]))


def test_a_record_with_a_format_error_keeps_its_position_when_read_in_blocks(tmp_path, monkeypatch):
    bad = scale_record("ku-2")
    bad["question"] = SENTINEL
    del bad["haystack_dates"]
    path = write(tmp_path, [scale_record("ku-1"), bad])
    monkeypatch.setattr(dataset_module, "READ_CHUNK", 32)

    with pytest.raises(DatasetError, match="record 2 lacks the keys: haystack_dates") as caught:
        load_dataset(path, answerable=1, abstention=0)

    assert SENTINEL not in str(caught.value)


@pytest.mark.slow
def test_a_file_far_larger_than_the_peak_memory_is_read_one_record_at_a_time(tmp_path):
    """150 MB em 30 registros de 5 MB: o pico fica abaixo de um terço do arquivo."""
    path = tmp_path / "big.json"
    padding = "x" * 5_000_000
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write("[")
        for number in range(30):
            record = scale_record(f"ku-{number}", sessions=2, evidence=("s1",))
            record["haystack_sessions"][0][1]["content"] = padding
            handle.write(("," if number else "") + json.dumps(record))
        handle.write("]")
    size = path.stat().st_size

    tracemalloc.start()
    started = time.monotonic()
    dataset = load_dataset(path, answerable=1, abstention=0)
    seconds = time.monotonic() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert [q.question_id for q in dataset.questions] == ["ku-0"]
    assert dataset.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert size > 150_000_000
    assert peak < size / 3, f"peak {peak / 1e6:.1f} MB for a file of {size / 1e6:.0f} MB"
    assert seconds < 120


# --- M9.4.2: texto do event com as sessões inteiras ----------------------------------------


def test_full_session_text_labels_every_turn_in_order():
    turns = [
        {"role": "user", "content": "a"},
        {"role": "assistant", "content": "x"},
        {"role": "user", "content": "b"},
    ]

    assert full_session_text(turns) == "User: a\n\nAssistant: x\n\nUser: b"


def test_full_sessions_make_the_event_text_the_whole_session_and_the_default_stays_user_only(
    tmp_path,
):
    record = scale_record("ku-1", sessions=2, evidence=("s1",))
    path = write(tmp_path, [record])

    whole = load_dataset(path, answerable=1, abstention=0, full_sessions=True)
    default = load_dataset(path, answerable=1, abstention=0)

    assert [e.text for e in whole.questions[0].events] == [
        "User: user said s0\n\nAssistant: assistant said s0",
        "User: user said s1\n\nAssistant: assistant said s1",
    ]
    assert [e.text for e in default.questions[0].events] == ["user said s0", "user said s1"]
    assert whole.full_sessions is True
    assert default.full_sessions is False
    # Só o texto do event muda: as datas e as fontes são as mesmas.
    assert [(e.occurred_at, e.source) for e in whole.questions[0].events] == [
        (e.occurred_at, e.source) for e in default.questions[0].events
    ]


def test_full_sessions_without_answer_session_ids_is_refused_and_the_default_still_loads(
    tmp_path,
):
    record = scale_record("ku-1", sessions=2, evidence=("s1",))
    del record["answer_session_ids"]
    path = write(tmp_path, [record])

    with pytest.raises(DatasetError, match="record 1 lacks the keys: answer_session_ids"):
        load_dataset(path, answerable=1, abstention=0, full_sessions=True)
    plain = load_dataset(path, answerable=1, abstention=0)

    assert [e.text for e in plain.questions[0].events] == ["user said s0", "user said s1"]


def test_a_session_with_only_assistant_turns_is_valid_with_full_sessions_only(tmp_path):
    record = scale_record("ku-1", sessions=1, evidence=())
    record["haystack_sessions"] = [[{"role": "assistant", "content": "only me"}]]
    path = write(tmp_path, [record])

    whole = load_dataset(path, answerable=1, abstention=0, full_sessions=True)

    assert whole.questions[0].events[0].text == "Assistant: only me"
    with pytest.raises(DatasetError, match="session 1 has no user turn"):
        load_dataset(path, answerable=1, abstention=0)


def test_a_role_that_is_neither_user_nor_assistant_is_refused_without_its_content(tmp_path):
    record = scale_record("ku-1", sessions=1, evidence=())
    record["haystack_sessions"] = [
        [{"role": "user", "content": "a"}, {"role": "system", "content": SENTINEL}]
    ]

    with pytest.raises(DatasetError, match="record 1: a turn has a role other than") as caught:
        load_dataset(write(tmp_path, [record]), answerable=1, abstention=0, full_sessions=True)

    assert SENTINEL not in str(caught.value)


# --- M9.4.5: amostra de sessões -------------------------------------------------------------


@pytest.mark.parametrize("count", [2, 3, 6, 11])
@pytest.mark.parametrize("question_id", ["ku-1", "ku-2", "ku-3", "ku-4", "ku-5"])
def test_every_evidence_session_enters_the_sample_in_date_order(tmp_path, question_id, count):
    question = load_one(tmp_path, scale_record(question_id), sample_sessions=count)

    entered = sources(question)
    assert {"s3", "s9"} <= set(entered)
    assert len(entered) == count
    days = [event.occurred_at for event in question.events]
    assert days == sorted(days)  # as sessões `sN` são do dia N + 1: crescente em N
    assert entered == sorted(entered, key=lambda session_id: int(session_id[1:]))


def test_the_same_question_always_gets_the_same_sample_wherever_it_is_in_the_file(tmp_path):
    alone = load_one(tmp_path, scale_record("ku-7"), sample_sessions=5)
    again = load_one(tmp_path, scale_record("ku-7"), sample_sessions=5)
    others = [scale_record("ku-1"), scale_record("ku-9_abs"), scale_record("ku-7")]
    among_others = load_dataset(
        write(tmp_path, others, "other.json"),
        answerable=1,
        abstention=1,
        question_ids=("ku-7",),
        sample_sessions=5,
    )

    assert sources(alone) == sources(again) == sources(among_others.questions[-1])
    # A semente é fixa (não depende do processo): estes são os valores de sempre.
    assert sources(alone) == ["s1", "s2", "s3", "s7", "s9"]


def test_another_question_id_draws_another_sample_from_the_same_sessions(tmp_path):
    drawn = {
        tuple(sources(load_one(tmp_path, scale_record(f"ku-{n}", sessions=40), sample_sessions=6)))
        for n in range(20)
    }

    assert len(drawn) > 10  # com semente por pergunta, as amostras diferem


def test_a_sample_larger_than_the_haystack_keeps_every_session(tmp_path):
    question = load_one(tmp_path, scale_record("ku-1"), sample_sessions=500)

    assert len(question.events) == 12


def test_without_the_option_every_session_enters(tmp_path):
    question = load_one(tmp_path, scale_record("ku-1"))

    assert len(question.events) == 12


def test_the_sample_only_applies_to_the_questions_that_are_kept(tmp_path):
    unkept = scale_record("other-1", kind="multi-session")
    del unkept["answer_session_ids"]  # não vai à amostra: nem precisa da chave
    path = write(tmp_path, [unkept, scale_record("ku-1")])

    dataset = load_dataset(path, answerable=1, abstention=0, sample_sessions=4)

    assert [q.question_id for q in dataset.questions] == ["ku-1"]
    assert dataset.sample_sessions == 4


@pytest.mark.parametrize("sample", [None, 6])
def test_the_evidence_marks_follow_the_evidence_sessions_not_the_first_session(tmp_path, sample):
    question = load_one(tmp_path, scale_record("ku-1"), sample_sessions=sample)

    # `s3` e `s9` são de evidência; a primeira sessão pode não ser: `older` é a primeira sessão
    # de `answer_session_ids` em ordem de data, `newer` são as demais.
    assert question.evidence == (
        EvidenceTurn("older", "user said s3"),
        EvidenceTurn("newer", "user said s9"),
    )


def test_a_session_of_evidence_without_has_answer_turns_still_counts_for_older(tmp_path):
    record = scale_record("ku-1", sessions=2, evidence=("s1",))
    record["answer_session_ids"] = ["s0", "s1"]  # `s0` é de evidência, mas não tem turno marcado

    question = load_one(tmp_path, record)

    assert question.evidence == (EvidenceTurn("newer", "user said s1"),)  # como antes da E9


@pytest.mark.parametrize("count", [0, -1, True, 2.5, "3"])
def test_a_sample_size_that_is_not_a_positive_whole_number_is_refused(tmp_path, count):
    with pytest.raises(DatasetError, match="--sample-sessions must be a positive whole number"):
        load_one(tmp_path, scale_record("ku-1"), sample_sessions=count)


def test_a_sample_below_the_number_of_evidence_sessions_is_refused_not_cut(tmp_path):
    with pytest.raises(DatasetError, match="record 1 has 2 evidence sessions, more than"):
        load_one(tmp_path, scale_record("ku-1"), sample_sessions=1)


def test_an_evidence_session_that_is_not_in_the_haystack_is_refused(tmp_path):
    record = scale_record("ku-1")
    record["answer_session_ids"] = ["s3", "missing"]

    with pytest.raises(DatasetError, match="an answer session is not in the haystack") as caught:
        load_one(tmp_path, record, sample_sessions=5)

    assert "missing" not in str(caught.value)


@pytest.mark.parametrize(
    ("value", "message"),
    [
        (None, "lacks the keys: answer_session_ids"),
        ([], "answer_session_ids must be a non-empty list"),
        ([3], "answer_session_ids must be a list of strings"),
        ("s3", "answer_session_ids must be a list of strings"),
    ],
)
def test_a_missing_or_bad_answer_session_ids_is_refused_with_a_sample(tmp_path, value, message):
    record = scale_record("ku-1")
    if value is None:
        del record["answer_session_ids"]
    else:
        record["answer_session_ids"] = value

    with pytest.raises(DatasetError, match=message):
        load_one(tmp_path, record, sample_sessions=5)
