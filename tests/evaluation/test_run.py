"""Execução e relatório da E5a (PRD E5a, §5.7, M5a.3.2): só `FakeClient`, rede bloqueada."""

import json
import math
from datetime import UTC, datetime

import pytest

from llm_memory.evaluation.answer import FLAT, SUCCESSION
from llm_memory.evaluation.dataset import Dataset, EvidenceTurn, Question, SessionEvent
from llm_memory.evaluation.judge import assignment
from llm_memory.evaluation.pricing import PricingError, cost_usd
from llm_memory.evaluation.run import (
    RESULT_NAME,
    STAGES,
    SUMMARY_NAME,
    CostCeilingError,
    EvalError,
    format_summary,
    run_eval,
)
from llm_memory.llm import FakeClient, LLMError
from llm_memory.storage import Layout, Store
from llm_memory.storage.check import check as check_storage

MODELS = {
    "extraction": "claude-haiku-5-5",
    "consolidation": "claude-sonnet-5-5",
    "answer": "claude-sonnet-5-5",
    "judge": "claude-haiku-5-5",
}
SHA = "ab" * 32
NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)
OLD = ("The user swims 20 laps.", ["I swim 20 laps"])
NEW = ("The user swims 40 laps.", ["I swim 40 laps"])
LINK_2_TO_1 = {"links": [{"memory": "2", "related": ["1"]}]}  # chamada 1 da `consolidation`
SUPERSEDE_2_OVER_1 = {"decisions": [{"memory": "2", "outcome": "supersede", "target": "1"}]}
CALLS = (
    7  # 2 de extração, 2 de consolidação (só o 2.º event tem candidato), 2 de leitura, 1 de juiz
)
NO_OUTCOMES = dict.fromkeys(("merge", "supersede", "branch", "late_event", "new_root"), 0)
FAKE_USAGE = (100, 10)  # *tokens* de cada resposta do `FakeClient`


def make_question(question_id="q1", *, abstention=False, sessions=2) -> Question:
    events = (
        SessionEvent("I swim 20 laps at the pool.", "2023-05-02T07:15:00", "longmemeval:old"),
        SessionEvent("I swim 40 laps at the pool now.", "2023-06-20T18:30:00", "longmemeval:new"),
    )
    return Question(
        question_id=question_id,
        question="How many laps do I swim now?",
        answer="EXPECTED-ANSWER-MARKER",
        question_date="2023/07/01 (Sat) 09:00",
        abstention=abstention,
        events=events[:sessions],
        evidence=(EvidenceTurn("older", "EVIDENCE-OLD-MARKER"),),
    )


def make_dataset(*questions: Question) -> Dataset:
    return Dataset(sha256=SHA, questions=questions)


def extraction_reply(*memories):
    return {"memories": [{"title": title, "excerpts": excerpts} for title, excerpts in memories]}


def judge_reply(
    question_id, *, succession="current", flat="obsolete", obsolete="no", current="yes"
):
    labels = {SUCCESSION: succession, FLAT: flat}
    first, second = assignment(question_id)
    return {
        "label_a": labels[first],
        "label_b": labels[second],
        "surface_has_obsolete": obsolete,
        "surface_has_current": current,
    }


def scripts(*question_ids, judge=None) -> dict[str, list]:
    """Respostas das 7 chamadas por pergunta com duas sessões, agrupadas por estágio."""
    script: dict[str, list] = {stage: [] for stage in STAGES}
    for question_id in question_ids:
        script["extraction"] += [extraction_reply(OLD), extraction_reply(NEW)]
        script["consolidation"] += [LINK_2_TO_1, SUPERSEDE_2_OVER_1]
        script["answer"] += [{"answer": "ANSWER-SUC"}, {"answer": "ANSWER-FLAT"}]
        script["judge"].append((judge or {}).get(question_id) or judge_reply(question_id))
    return script


def clients_for(script: dict[str, list]) -> dict[str, FakeClient]:
    return {stage: FakeClient(replies) for stage, replies in script.items()}


def total_calls(clients) -> int:
    return sum(len(client.calls) for client in clients.values())


def run(dataset, out, clients, **kwargs):
    kwargs.setdefault("max_cost_usd", 100.0)
    kwargs.setdefault("now", NOW)
    return run_eval(dataset, out=out, clients=clients, models=MODELS, **kwargs)


def read_result(out, question_id="q1") -> dict:
    return json.loads((out / question_id / RESULT_NAME).read_text(encoding="utf-8"))


def stage_cost(stage: str, calls_made: int) -> float:
    return cost_usd(MODELS[stage], calls_made * FAKE_USAGE[0], calls_made * FAKE_USAGE[1])


@pytest.fixture
def out(tmp_path):
    return tmp_path / "saida"


# --- as sete chamadas por pergunta ---------------------------------------------------------


def test_a_question_with_two_sessions_makes_exactly_7_calls_to_the_llm(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    assert total_calls(clients) == CALLS
    assert [len(clients[stage].calls) for stage in STAGES] == [2, 2, 2, 1]


def test_the_7_calls_come_in_order_when_one_client_serves_every_stage(out):
    script = scripts("q1")
    shared = FakeClient(
        script["extraction"] + script["consolidation"] + script["answer"] + script["judge"]
    )
    clients = dict.fromkeys(STAGES, shared)

    run(make_dataset(make_question()), out, clients)

    assert len(shared.calls) == CALLS
    kinds = [list(call["schema"]["properties"]) for call in shared.calls]
    assert kinds == [
        ["memories"],
        ["memories"],
        ["links"],
        ["decisions"],
        ["answer"],
        ["answer"],
        ["label_a", "label_b", "surface_has_obsolete", "surface_has_current"],
    ]


def test_a_question_with_one_session_makes_4_calls_and_none_to_the_consolidation(out):
    script = scripts("q1")
    script["extraction"], script["consolidation"] = script["extraction"][:1], []
    clients = clients_for(script)

    run(make_dataset(make_question(sessions=1)), out, clients)

    assert [len(clients[stage].calls) for stage in STAGES] == [1, 0, 2, 1]


def test_the_events_are_ingested_in_order_with_source_and_occurred_at(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    calls = clients["extraction"].calls
    assert "I swim 20 laps at the pool." in calls[0]["messages"][0]["content"]
    assert "I swim 40 laps at the pool now." in calls[1]["messages"][0]["content"]
    with Store.open(Layout(out / "q1")) as store:
        rows = store.db.conn.execute(
            "SELECT source, occurred_at FROM events ORDER BY id"
        ).fetchall()
    assert rows == [
        ("longmemeval:old", "2023-05-02T07:15:00"),
        ("longmemeval:new", "2023-06-20T18:30:00"),
    ]


def test_succession_gets_only_the_heads_and_flat_also_the_superseded_memory(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    succession, flat = (call["messages"][0]["content"] for call in clients["answer"].calls)
    assert "[2] The user swims 40 laps." in succession
    assert "The user swims 20 laps." not in succession
    assert "[1] The user swims 20 laps." in flat
    assert "[2] The user swims 40 laps." in flat
    assert clients["answer"].calls[0]["system"] == clients["answer"].calls[1]["system"]


def test_flat_gets_every_extracted_memory_once_including_the_merged_one(out):
    script = scripts("q1")
    script["consolidation"] = [
        LINK_2_TO_1,
        {"decisions": [{"memory": "2", "outcome": "merge", "target": "1"}]},
    ]
    clients = clients_for(script)

    run(make_dataset(make_question()), out, clients)

    succession, flat = (call["messages"][0]["content"] for call in clients["answer"].calls)
    assert "[2]" not in succession  # `merged` não é `head`
    assert flat.count("[1] The user swims 20 laps.") == 1
    assert flat.count("[2] The user swims 40 laps.") == 1  # `merged`, mas extraída
    assert read_result(out)["decisions"] == [[1, "new_root", None], [2, "merge", 1]]


def test_the_reader_never_receives_the_evidence_or_the_expected_answer(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    for call in clients["answer"].calls:
        text = call["system"] + call["messages"][0]["content"]
        assert "EVIDENCE-OLD-MARKER" not in text
        assert "EXPECTED-ANSWER-MARKER" not in text
    judge_text = clients["judge"].calls[0]["messages"][0]["content"]
    assert "EVIDENCE-OLD-MARKER" in judge_text
    assert "EXPECTED-ANSWER-MARKER" in judge_text


def test_the_judge_gets_the_heads_titles_and_not_the_condition_names(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    (call,) = clients["judge"].calls
    content = call["messages"][0]["content"]
    assert content.endswith("Memories:\nThe user swims 40 laps.")  # só o `head` vigente
    for name in (SUCCESSION, FLAT):
        assert name not in call["system"] + content


# --- result.json e summary.json ------------------------------------------------------------


def test_result_json_has_the_fields_of_the_prd_and_the_cost_of_each_stage(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    result = read_result(out)
    assert result["question_id"] == "q1"
    assert result["is_abstention"] is False
    assert result["event_ids"] == [1, 2]
    assert result["memory_ids"] == [[1], [2]]
    assert result["decisions"] == [[1, "new_root", None], [2, "supersede", 1]]
    assert result["outcomes"] == {**NO_OUTCOMES, "supersede": 1, "new_root": 1}
    assert result["refusals"] == []
    assert result["conditions"] == {
        SUCCESSION: {"answer": "ANSWER-SUC", "label": "current"},
        FLAT: {"answer": "ANSWER-FLAT", "label": "obsolete"},
    }
    assert result["diagnostic"] == {"surface_has_obsolete": False, "surface_has_current": True}
    calls_by_stage = dict(zip(STAGES, [2, 2, 2, 1], strict=True))
    for stage in STAGES:
        usage = result["stages"][stage]
        assert usage["calls"] == calls_by_stage[stage]
        assert usage["input_tokens"] == 100 * calls_by_stage[stage]
        assert usage["output_tokens"] == 10 * calls_by_stage[stage]
        assert usage["cost_usd"] == pytest.approx(stage_cost(stage, calls_by_stage[stage]))
    assert result["cost_usd"] == pytest.approx(
        sum(stage_cost(stage, calls_by_stage[stage]) for stage in STAGES)
    )


def test_each_question_has_its_own_memory_db_that_passes_check(out):
    run(
        make_dataset(make_question("q1"), make_question("q2")),
        out,
        clients_for(scripts("q1", "q2")),
    )

    for question_id in ("q1", "q2"):
        assert (out / question_id / "memory.db").is_file()
        assert (out / question_id / RESULT_NAME).is_file()
        assert check_storage(out / question_id) == []
    assert sorted(path.name for path in out.iterdir()) == ["q1", "q2", SUMMARY_NAME]


def test_the_summary_counts_labels_by_condition_with_abstentions_apart(out):
    dataset = make_dataset(
        make_question("q1"), make_question("q2"), make_question("q3_abs", abstention=True)
    )
    clients = clients_for(
        scripts(
            "q1",
            "q2",
            "q3_abs",
            judge={
                "q1": judge_reply("q1", succession="current", flat="obsolete", obsolete="yes"),
                "q2": judge_reply("q2", succession="wrong", flat="current", current="no"),
                "q3_abs": judge_reply("q3_abs", succession="abstained", flat="wrong"),
            },
        )
    )

    summary = run(dataset, out, clients)

    zero = dict.fromkeys(("current", "obsolete", "wrong", "abstained"), 0)
    assert summary["labels"] == {
        SUCCESSION: {
            "answerable": {**zero, "current": 1, "wrong": 1},
            "abstention": {**zero, "abstained": 1},
        },
        FLAT: {
            "answerable": {**zero, "current": 1, "obsolete": 1},
            "abstention": {**zero, "wrong": 1},
        },
    }
    assert summary["questions"] == {"total": 3, "answerable": 2, "abstention": 1}
    assert summary["outcomes"] == {**NO_OUTCOMES, "supersede": 3, "new_root": 3}
    assert summary["refusals"] == 0
    assert summary["diagnostic"] == {"surface_has_obsolete": 1, "surface_has_current": 2}


def test_the_summary_has_the_costs_hash_models_and_date_and_is_written_to_disk(out):
    clients = clients_for(scripts("q1", "q2"))

    summary = run(make_dataset(make_question("q1"), make_question("q2")), out, clients)

    assert json.loads((out / SUMMARY_NAME).read_text(encoding="utf-8")) == summary
    assert summary["dataset_sha256"] == SHA
    assert summary["models"] == MODELS
    assert summary["date"] == "2026-12-13T12:00:00+00:00"
    by_stage = {
        stage: 2 * stage_cost(stage, n) for stage, n in zip(STAGES, [2, 2, 2, 1], strict=True)
    }
    assert summary["cost"]["by_stage"] == pytest.approx(by_stage)
    assert summary["cost"]["total"] == pytest.approx(sum(by_stage.values()))
    assert summary["cost"]["extraction_per_event"] == pytest.approx(by_stage["extraction"] / 4)
    assert summary["cost"]["consolidation_per_call"] == pytest.approx(by_stage["consolidation"] / 4)


def test_with_no_consolidation_call_the_cost_per_consolidation_is_null(out):
    script = scripts("q1")
    script["extraction"], script["consolidation"] = script["extraction"][:1], []

    summary = run(make_dataset(make_question(sessions=1)), out, clients_for(script))

    assert summary["cost"]["consolidation_per_call"] is None
    assert "per consolidation call: n/a" in format_summary(summary)


def test_the_table_shows_counts_outcomes_diagnostics_cost_models_hash_and_date(out):
    summary = run(make_dataset(make_question()), out, clients_for(scripts("q1")))

    table = format_summary(summary)

    assert f"Dataset SHA-256: {SHA}" in table
    assert "Date: 2026-12-13T12:00:00+00:00" in table
    assert "extraction=claude-haiku-5-5, consolidation=claude-sonnet-5-5" in table
    assert "Questions: 1 (1 answerable, 0 abstention)" in table
    assert "Labels, answerable questions" in table
    assert "Labels, abstention questions" in table
    assert "succession" in table
    assert "flat" in table
    assert (
        "Outcomes: merge 0, supersede 1, branch 0, late_event 0, new_root 1 (refusals: 0)" in table
    )
    assert "obsolete value in 0 and current value in 1 of 1 questions" in table
    assert f"total {summary['cost']['total']:.4f}" in table
    assert "Cost per event (extraction): US$ " in table
    for hidden in ("ANSWER-SUC", "swims", "EXPECTED-ANSWER-MARKER"):  # sem conteúdo
        assert hidden not in table


def test_progress_is_reported_per_question_without_content(out):
    messages: list[str] = []

    run(make_dataset(make_question()), out, clients_for(scripts("q1")), progress=messages.append)
    run(
        make_dataset(make_question()),
        out,
        clients_for({s: [] for s in STAGES}),
        progress=messages.append,
    )

    assert messages[0].startswith("question q1: done, cost US$ 0.")
    assert messages[1] == "question q1: already complete, skipped"


# --- retomada ------------------------------------------------------------------------------


def test_a_complete_question_is_skipped_without_calling_the_llm(out):
    dataset = make_dataset(make_question())
    first = run(dataset, out, clients_for(scripts("q1")))
    silent = clients_for({stage: [] for stage in STAGES})  # qualquer chamada falha

    again = run(dataset, out, silent)

    assert total_calls(silent) == 0
    assert again["labels"] == first["labels"]
    assert again["cost"]["total"] == pytest.approx(first["cost"]["total"])


def test_an_incomplete_question_is_redone_from_scratch(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    (out / "q1" / RESULT_NAME).unlink()  # a execução caiu antes de gravar o resultado
    leftover = out / "q1" / "leftover.txt"
    leftover.write_text("stale", encoding="utf-8")
    clients = clients_for(scripts("q1"))

    run(dataset, out, clients)

    assert total_calls(clients) == CALLS
    assert not leftover.exists()
    assert read_result(out)["event_ids"] == [1, 2]  # banco novo: os `id`s recomeçam
    assert check_storage(out / "q1") == []


@pytest.mark.parametrize(
    "content",
    ['{"question_id": "q1"', "[]", '{"question_id": "q1", "cost_usd": 1}', "\x00"],
    ids=["truncated", "not-an-object", "missing-keys", "garbage"],
)
def test_an_unreadable_or_partial_result_json_counts_as_incomplete(out, content):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    (out / "q1" / RESULT_NAME).write_text(content, encoding="utf-8")
    clients = clients_for(scripts("q1"))

    run(dataset, out, clients)

    assert total_calls(clients) == CALLS
    assert read_result(out)["question_id"] == "q1"


def test_a_result_json_of_another_question_or_with_a_bad_cost_is_incomplete(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    path = out / "q1" / RESULT_NAME
    for change in ({"question_id": "other"}, {"cost_usd": "free"}):
        path.write_text(json.dumps({**read_result(out), **change}), encoding="utf-8")
        clients = clients_for(scripts("q1"))

        run(dataset, out, clients)

        assert total_calls(clients) == CALLS


def test_a_result_json_that_is_not_readable_is_incomplete(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    path = out / "q1" / RESULT_NAME
    path.write_bytes(b"\xff\xfe")  # não é UTF-8
    clients = clients_for(scripts("q1"))

    run(dataset, out, clients)

    assert total_calls(clients) == CALLS


def test_only_the_missing_questions_are_run_when_resuming(out):
    first = make_dataset(make_question("q1"))
    run(first, out, clients_for(scripts("q1")))
    clients = clients_for(scripts("q2", "q3"))

    summary = run(
        make_dataset(make_question("q1"), make_question("q2"), make_question("q3")), out, clients
    )

    assert total_calls(clients) == 2 * CALLS
    assert summary["questions"]["total"] == 3
    assert sorted(path.name for path in out.iterdir()) == ["q1", "q2", "q3", SUMMARY_NAME]


# --- teto de custo -------------------------------------------------------------------------


def test_the_ceiling_stops_with_the_accumulated_cost_before_any_call(out):
    dataset = make_dataset(make_question("q1"), make_question("q2"))
    first = run(make_dataset(make_question("q1")), out, clients_for(scripts("q1")))
    spent = first["cost"]["total"]
    clients = clients_for(scripts("q2"))

    with pytest.raises(CostCeilingError) as stopped:
        run(dataset, out, clients, max_cost_usd=spent / 2)

    assert total_calls(clients) == 0
    assert not (out / "q2").exists()
    assert stopped.value.spent == pytest.approx(spent)
    assert stopped.value.ceiling == spent / 2
    assert f"spent US$ {spent:.4f}" in str(stopped.value)


def test_a_cost_equal_to_the_ceiling_does_not_stop(out):
    first = run(make_dataset(make_question("q1")), out, clients_for(scripts("q1")))
    clients = clients_for(scripts("q2"))

    run(
        make_dataset(make_question("q1"), make_question("q2")),
        out,
        clients,
        max_cost_usd=first["cost"]["total"],
    )

    assert total_calls(clients) == CALLS


def test_the_ceiling_is_checked_before_each_question_and_keeps_the_finished_ones(out):
    dataset = make_dataset(make_question("q1"), make_question("q2"), make_question("q3"))
    clients = clients_for(scripts("q1", "q2", "q3"))

    with pytest.raises(CostCeilingError):
        run(dataset, out, clients, max_cost_usd=1e-9)

    assert total_calls(clients) == CALLS  # só a q1: o acumulado era 0 antes dela
    assert (out / "q1" / RESULT_NAME).is_file()
    assert not (out / "q2").exists()
    assert not (out / SUMMARY_NAME).exists()


def test_the_cost_of_existing_results_counts_even_for_questions_not_yet_visited(out):
    run(make_dataset(make_question("q2")), out, clients_for(scripts("q2")))
    clients = clients_for(scripts("q1"))

    with pytest.raises(CostCeilingError):
        run(make_dataset(make_question("q1"), make_question("q2")), out, clients, max_cost_usd=1e-9)

    assert total_calls(clients) == 0  # o gasto da q2 já passa do teto, e a q1 é a primeira


def test_a_finished_run_resumes_even_with_a_ceiling_below_what_was_spent(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))

    summary = run(dataset, out, clients_for({s: [] for s in STAGES}), max_cost_usd=1e-9)

    assert summary["questions"]["total"] == 1


@pytest.mark.parametrize("ceiling", [0, -1.0, math.nan, math.inf])
def test_a_ceiling_that_is_not_a_positive_number_is_refused_before_anything_is_created(
    out, ceiling
):
    with pytest.raises(EvalError, match="--max-cost-usd must be a positive number"):
        run(make_dataset(make_question()), out, clients_for(scripts("q1")), max_cost_usd=ceiling)

    assert not out.exists()


# --- argumentos ----------------------------------------------------------------------------


def test_a_model_without_a_price_is_refused_before_anything_is_created(out):
    clients = clients_for(scripts("q1"))

    with pytest.raises(PricingError, match="no price for model 'claude-opus-9'"):
        run_eval(
            make_dataset(make_question()),
            out=out,
            max_cost_usd=1.0,
            clients=clients,
            models={**MODELS, "answer": "claude-opus-9"},
        )

    assert total_calls(clients) == 0
    assert not out.exists()


def test_limit_and_question_ids_select_in_dataset_order(out):
    dataset = make_dataset(make_question("q1"), make_question("q2"), make_question("q3"))

    summary = run(dataset, out, clients_for(scripts("q3", "q1")), question_ids=["q3", "q1"])
    assert summary["questions"]["total"] == 2
    assert sorted(path.name for path in out.iterdir()) == ["q1", "q3", SUMMARY_NAME]

    other = out.parent / "outra"
    summary = run(dataset, other, clients_for(scripts("q1")), limit=1)
    assert summary["questions"]["total"] == 1
    assert sorted(path.name for path in other.iterdir()) == ["q1", SUMMARY_NAME]


def test_the_limit_applies_after_the_question_ids(out):
    dataset = make_dataset(make_question("q1"), make_question("q2"), make_question("q3"))

    summary = run(dataset, out, clients_for(scripts("q2")), question_ids=["q2", "q3"], limit=1)

    assert summary["questions"]["total"] == 1
    assert (out / "q2").is_dir()
    assert not (out / "q3").exists()


def test_an_unknown_question_id_is_refused_with_the_id_and_nothing_is_created(out):
    with pytest.raises(EvalError, match="unknown question ids: nope, q9"):
        run(make_dataset(make_question()), out, clients_for({}), question_ids=["q1", "nope", "q9"])

    assert not out.exists()


def test_a_limit_below_one_is_refused(out):
    with pytest.raises(EvalError, match="--limit must be at least 1"):
        run(make_dataset(make_question()), out, clients_for({}), limit=0)


@pytest.mark.parametrize("question_id", ["../fora", "a/b", "", ".oculto", "x y"])
def test_a_question_id_that_is_not_a_plain_folder_name_is_refused(out, question_id):
    clients = clients_for(scripts("q1"))

    with pytest.raises(EvalError, match="is not usable as a folder name"):
        run(make_dataset(make_question(question_id)), out, clients)

    assert total_calls(clients) == 0
    assert not (out.parent / "fora").exists()


# --- erros do LLM e da extração ------------------------------------------------------------


def test_an_llm_error_names_the_question_and_leaves_it_to_be_redone(out):
    dataset = make_dataset(make_question())
    script = scripts("q1")
    script["answer"] = [
        {"answer": "ANSWER-SUC"},
        LLMError("Anthropic API returned HTTP status 500"),
    ]

    with pytest.raises(EvalError, match="question q1: Anthropic API returned HTTP status 500"):
        run(dataset, out, clients_for(script))

    assert not (out / "q1" / RESULT_NAME).exists()
    assert not (out / SUMMARY_NAME).exists()
    clients = clients_for(scripts("q1"))
    run(dataset, out, clients)  # a retomada refaz do zero
    assert total_calls(clients) == CALLS


def test_an_llm_error_of_the_consolidation_is_an_eval_error_with_the_question_id(out):
    script = scripts("q1")
    script["consolidation"] = [LLMError("Anthropic API returned HTTP status 529")]

    with pytest.raises(EvalError, match="question q1: Anthropic API returned HTTP status 529"):
        run(make_dataset(make_question()), out, clients_for(script))

    assert not (out / "q1" / RESULT_NAME).exists()


def test_the_consolidation_uses_its_model_and_links_decisions_to_ingestion(out):
    run(make_dataset(make_question()), out, clients_for(scripts("q1")))

    with Store.open(Layout(out / "q1")) as store:
        found = [store.get_decision(1), store.get_decision(2)]
    assert [(d.linked_by, d.model) for d in found] == [("ingestion", MODELS["consolidation"])] * 2


def test_an_event_without_a_valid_memory_is_an_eval_error_with_the_question_id(out):
    bad = extraction_reply(("The user swims 20 laps.", ["not in the text"]))
    script = scripts("q1")
    script["extraction"] = [bad] * 3

    with pytest.raises(EvalError, match="question q1: no valid memory was extracted"):
        run(make_dataset(make_question()), out, clients_for(script))

    assert not (out / "q1" / RESULT_NAME).exists()


def test_a_refused_proposal_stays_pending_and_is_listed_in_refusals(out):
    script = scripts("q1")
    script["consolidation"] = [
        LINK_2_TO_1,
        {"decisions": [{"memory": "2", "outcome": "supersede", "target": ""}]},
    ]
    clients = clients_for(script)

    summary = run(make_dataset(make_question()), out, clients)

    result = read_result(out)
    assert result["decisions"] == [[1, "new_root", None]]  # a 2 ficou `pending`, sem `decision`
    assert result["outcomes"] == {**NO_OUTCOMES, "new_root": 1}
    assert result["refusals"] == [[2, "rule 3: supersede without a target"]]
    assert summary["outcomes"] == {**NO_OUTCOMES, "new_root": 1}
    assert summary["refusals"] == 1
    assert "(refusals: 1)" in format_summary(summary)
    # sem `supersede`, as duas condições recebem as mesmas `memory`
    succession, flat = (call["messages"][0]["content"] for call in clients["answer"].calls)
    assert succession == flat
