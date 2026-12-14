"""Execução e relatório da E5b/E7 (PRD E5b, §5.7; PRD E7, §5.4): só `FakeClient`, rede bloqueada."""

import hashlib
import json
import math
import re
from datetime import UTC, datetime

import pytest

from llm_memory.evaluation.answer import (
    AGENT,
    AGENT_CHECKED,
    CONDITIONS,
    FLAT_DATED,
    SUCCESSION,
    SYSTEM,
    SYSTEM_FLAT_DATED,
)
from llm_memory.evaluation.dataset import (
    Dataset,
    DatasetError,
    EvidenceTurn,
    Question,
    SessionEvent,
)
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
from llm_memory.harness import MAX_CHECK_TURNS, MAX_TURNS
from llm_memory.llm import FakeClient, LLMError, scripted_turn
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
# 2 de extração, 2 de consolidação (só o 2.º event tem candidato), 5 de leitura (`succession`, 2
# turnos de leitura e 1 de conferência do *harness*, `flat_dated`) e 1 de juiz
CALLS = 10
CALLS_BY_STAGE = [2, 2, 5, 1]  # a chamada do *harness* (3 turnos) conta uma vez
AGENT_TURNS = [  # leitura (2 turnos) e conferência (1 turno)
    scripted_turn(tool_calls=[("open_memory", {"id": 2})]),
    scripted_turn("ANSWER-AGENT"),
    scripted_turn("ANSWER-AGENT-CHECKED"),
]
ZERO = dict.fromkeys(("correct", "other_version", "wrong", "abstained"), 0)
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


def make_dataset(*questions: Question, default=None) -> Dataset:
    ids = tuple(question.question_id for question in questions)
    return Dataset(sha256=SHA, questions=questions, default_ids=ids if default is None else default)


def extraction_reply(*memories):
    return {
        "memories": [
            {"title": title, "description": title, "excerpts": excerpts}
            for title, excerpts in memories
        ]
    }


def judge_reply(
    question_id,
    *,
    succession="correct",
    agent="correct",
    agent_checked="correct",
    flat_dated="other_version",
    asks="current",
):
    labels = {
        SUCCESSION: succession,
        AGENT: agent,
        AGENT_CHECKED: agent_checked,
        FLAT_DATED: flat_dated,
    }
    first, second, third, fourth = assignment(question_id)
    return {
        "label_a": labels[first],
        "label_b": labels[second],
        "label_c": labels[third],
        "label_d": labels[fourth],
        "asks_for": asks,
    }


def scripts(*question_ids, judge=None, agent=None) -> dict[str, list]:
    """Respostas das 10 chamadas por pergunta com duas sessões, agrupadas por estágio."""
    script: dict[str, list] = {stage: [] for stage in STAGES}
    for question_id in question_ids:
        script["extraction"] += [extraction_reply(OLD), extraction_reply(NEW)]
        script["consolidation"] += [LINK_2_TO_1, SUPERSEDE_2_OVER_1]
        script["answer"] += [{"answer": "ANSWER-SUC"}, *(agent or AGENT_TURNS)]
        script["answer"].append({"answer": "ANSWER-FLAT"})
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


# --- as dez chamadas por pergunta ---------------------------------------------------------


def test_a_question_with_two_sessions_makes_exactly_10_calls_to_the_llm(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    assert total_calls(clients) == CALLS
    assert [len(clients[stage].calls) for stage in STAGES] == CALLS_BY_STAGE


def test_the_calls_come_in_order_when_one_client_serves_every_stage(out):
    script = scripts("q1")
    shared = FakeClient(
        script["extraction"] + script["consolidation"] + script["answer"] + script["judge"]
    )
    clients = dict.fromkeys(STAGES, shared)

    run(make_dataset(make_question()), out, clients)

    assert len(shared.calls) == CALLS
    kinds = [
        list(call["schema"]["properties"]) if "schema" in call else "tools" for call in shared.calls
    ]
    assert kinds == [
        ["memories"],
        ["memories"],
        ["links"],
        ["decisions"],
        ["answer"],  # succession
        "tools",  # harness, leitura, turno 1
        "tools",  # harness, leitura, turno 2
        "tools",  # harness, conferência (a mesma chamada dá `agent` e `agent_checked`)
        ["answer"],  # flat_dated
        ["label_a", "label_b", "label_c", "label_d", "asks_for"],
    ]


def test_a_question_with_one_session_makes_none_to_the_consolidation(out):
    script = scripts("q1")
    script["extraction"], script["consolidation"] = script["extraction"][:1], []
    clients = clients_for(script)

    run(make_dataset(make_question(sessions=1)), out, clients)

    assert [len(clients[stage].calls) for stage in STAGES] == [1, 0, 5, 1]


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


def test_succession_gets_only_the_heads_and_flat_dated_also_the_superseded_memory_with_dates(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    calls = clients["answer"].calls
    succession, flat_dated = calls[0]["messages"][0]["content"], calls[4]["messages"][0]["content"]
    assert "[2] The user swims 40 laps." in succession
    assert "The user swims 20 laps." not in succession
    assert "[1] (2023-05-02) The user swims 20 laps." in flat_dated
    assert "[2] (2023-06-20) The user swims 40 laps." in flat_dated
    assert (calls[0]["system"], calls[4]["system"]) == (SYSTEM, SYSTEM_FLAT_DATED)


def test_flat_dated_gets_every_extracted_memory_once_including_the_merged_one(out):
    script = scripts("q1")
    script["consolidation"] = [
        LINK_2_TO_1,
        {"decisions": [{"memory": "2", "outcome": "merge", "target": "1"}]},
    ]
    clients = clients_for(script)

    run(make_dataset(make_question()), out, clients)

    calls = clients["answer"].calls
    succession, flat_dated = calls[0]["messages"][0]["content"], calls[4]["messages"][0]["content"]
    assert "[2]" not in succession  # `merged` não é `head`
    assert flat_dated.count("[1] (2023-05-02) The user swims 20 laps.") == 1
    assert (
        flat_dated.count("[2] (2023-06-20) The user swims 40 laps.") == 1
    )  # `merged`, mas extraída
    assert read_result(out)["decisions"] == [[1, "new_root", None], [2, "merge", 1]]


def test_the_reader_never_receives_the_evidence_or_the_expected_answer(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    for call in clients["answer"].calls:  # as três condições, inclusive os turnos do `agent`
        text = call["system"] + call["messages"][0]["content"]
        assert "EVIDENCE-OLD-MARKER" not in text
        assert "EXPECTED-ANSWER-MARKER" not in text
    judge_text = clients["judge"].calls[0]["messages"][0]["content"]
    assert "EVIDENCE-OLD-MARKER" in judge_text
    assert "EXPECTED-ANSWER-MARKER" in judge_text


def test_the_judge_gets_the_four_answers_without_memories_or_condition_names(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    (call,) = clients["judge"].calls
    content = call["messages"][0]["content"]
    for answer in ("ANSWER-SUC", "ANSWER-AGENT", "ANSWER-AGENT-CHECKED", "ANSWER-FLAT"):
        assert answer in content
    assert "Memories:" not in content  # sem diagnóstico da `surface`
    assert "swims" not in content
    for name in CONDITIONS:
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
    assert result["asks_for"] == "current"
    assert "diagnostic" not in result
    assert list(result["conditions"]) == list(CONDITIONS)
    for condition, (answer, label, calls) in {
        SUCCESSION: ("ANSWER-SUC", "correct", 1),
        AGENT: ("ANSWER-AGENT", "correct", 2),  # só a fase de leitura
        AGENT_CHECKED: ("ANSWER-AGENT-CHECKED", "correct", 3),  # a chamada inteira
        FLAT_DATED: ("ANSWER-FLAT", "other_version", 1),
    }.items():
        found = result["conditions"][condition]
        assert (found["answer"], found["label"], found["calls"]) == (answer, label, calls)
        assert (found["input_tokens"], found["output_tokens"]) == (100 * calls, 10 * calls)
        assert found["cost_usd"] == pytest.approx(
            cost_usd(MODELS["answer"], 100 * calls, 10 * calls)
        )
    checked = result["conditions"][AGENT_CHECKED]
    assert checked["limit"] is None
    assert checked["read"] == {"turns": 2, "tool_calls": [["open_memory", 2]]}
    assert checked["check"] == {"turns": 1, "tool_calls": []}
    assert (
        not {"limit", "read", "check", "turns", "tool_calls"} & result["conditions"][AGENT].keys()
    )
    for stage in STAGES:
        usage = result["stages"][stage]
        calls = CALLS_BY_STAGE[STAGES.index(stage)]
        assert usage["calls"] == calls
        assert usage["input_tokens"] == 100 * calls
        assert usage["output_tokens"] == 10 * calls
        assert usage["cost_usd"] == pytest.approx(stage_cost(stage, calls))
    # a leitura do `agent` está dentro da `agent_checked`: a etapa e a pergunta contam uma vez
    assert result["stages"]["answer"]["cost_usd"] == pytest.approx(
        sum(found["cost_usd"] for name, found in result["conditions"].items() if name != AGENT)
    )
    assert result["cost_usd"] == pytest.approx(
        sum(stage_cost(stage, n) for stage, n in zip(STAGES, CALLS_BY_STAGE, strict=True))
    )


TOOL_TURN = scripted_turn(tool_calls=[("open_memory", {"id": 1})])


@pytest.mark.parametrize(
    ("phase", "turns", "initial", "calls", "limit"),
    [
        ("read", [TOOL_TURN] * MAX_TURNS, "", MAX_TURNS, {"read": 1, "check": 0}),
        (
            "check",
            [scripted_turn("ANSWER-AGENT"), *[TOOL_TURN] * MAX_CHECK_TURNS],
            "ANSWER-AGENT",
            1 + MAX_CHECK_TURNS,
            {"read": 0, "check": 1},
        ),
    ],
)
def test_a_phase_reaching_the_limit_is_recorded_with_an_empty_checked_answer(
    out, phase, turns, initial, calls, limit
):
    summary = run(make_dataset(make_question()), out, clients_for(scripts("q1", agent=turns)))

    conditions = read_result(out)["conditions"]
    assert (conditions[AGENT]["answer"], conditions[AGENT_CHECKED]["answer"]) == (initial, "")
    assert (conditions[AGENT_CHECKED]["limit"], conditions[AGENT_CHECKED]["calls"]) == (
        phase,
        calls,
    )
    assert summary["limit"] == limit
    assert (
        f"Harness limit reached: {limit['read']} in the read phase, {limit['check']} in the check "
        "phase, of 1 questions" in format_summary(summary)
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


def test_the_summary_separates_current_previous_and_abstention_by_the_judge(out):
    dataset = make_dataset(
        make_question("q1"),
        make_question("q2"),
        make_question("q3"),
        make_question("q4_abs", abstention=True),
    )
    clients = clients_for(
        scripts(
            "q1",
            "q2",
            "q3",
            "q4_abs",
            judge={
                "q1": judge_reply("q1", succession="correct", agent="correct", flat_dated="wrong"),
                "q2": judge_reply("q2", succession="other_version", agent="wrong", asks="previous"),
                "q3": judge_reply("q3", agent="other_version", flat_dated="correct"),
                # `asks_for` não conta na `_abs`: o grupo é `abstention`
                "q4_abs": judge_reply(
                    "q4_abs",
                    succession="abstained",
                    agent="abstained",
                    agent_checked="abstained",
                    flat_dated="wrong",
                    asks="previous",
                ),
            },
        )
    )

    summary = run(dataset, out, clients)

    assert summary["labels"] == {
        SUCCESSION: {
            "current": {**ZERO, "correct": 2},
            "previous": {**ZERO, "other_version": 1},
            "abstention": {**ZERO, "abstained": 1},
        },
        AGENT: {
            "current": {**ZERO, "correct": 1, "other_version": 1},
            "previous": {**ZERO, "wrong": 1},
            "abstention": {**ZERO, "abstained": 1},
        },
        AGENT_CHECKED: {
            "current": {**ZERO, "correct": 2},
            "previous": {**ZERO, "correct": 1},
            "abstention": {**ZERO, "abstained": 1},
        },
        FLAT_DATED: {
            "current": {**ZERO, "wrong": 1, "correct": 1},
            "previous": {**ZERO, "other_version": 1},
            "abstention": {**ZERO, "wrong": 1},
        },
    }
    assert summary["questions"] == {
        "total": 4,
        "answerable": 3,
        "abstention": 1,
        "current": 2,
        "previous": 1,
    }
    assert summary["changes"] == {"improved": 2, "worsened": 0, "same": 2, "other": 0}
    assert summary["outcomes"] == {**NO_OUTCOMES, "supersede": 4, "new_root": 4}
    assert summary["refusals"] == 0
    assert "diagnostic" not in summary


def test_the_summary_has_hash_models_date_calls_tokens_and_costs_and_is_written_to_disk(out):
    clients = clients_for(scripts("q1", "q2"))

    summary = run(make_dataset(make_question("q1"), make_question("q2")), out, clients)

    assert json.loads((out / SUMMARY_NAME).read_text(encoding="utf-8")) == summary
    assert summary["dataset_sha256"] == SHA
    assert summary["models"] == MODELS
    assert summary["date"] == "2026-12-13T12:00:00+00:00"
    assert summary["calls"] == {
        "total": 2 * CALLS,
        "by_stage": {s: 2 * n for s, n in zip(STAGES, CALLS_BY_STAGE, strict=True)},
    }
    assert summary["limit"] == {"read": 0, "check": 0}
    # *tokens* de entrada médios por resposta: o `agent` gasta 2 turnos de 100 e a conferida, 3
    assert summary["input_tokens_per_answer"] == {
        SUCCESSION: 100,
        AGENT: 200,
        AGENT_CHECKED: 300,
        FLAT_DATED: 100,
    }
    by_stage = {
        stage: 2 * stage_cost(stage, n) for stage, n in zip(STAGES, CALLS_BY_STAGE, strict=True)
    }
    cost = summary["cost"]
    assert cost["by_stage"] == pytest.approx(by_stage)
    assert cost["total"] == pytest.approx(sum(by_stage.values()))
    assert cost["extraction_per_event"] == pytest.approx(by_stage["extraction"] / 4)
    assert cost["consolidation_per_call"] == pytest.approx(by_stage["consolidation"] / 4)
    assert cost["per_question"] == pytest.approx(cost["total"] / 2)
    assert cost["per_answer"] == pytest.approx(
        {
            SUCCESSION: stage_cost("answer", 1),
            AGENT: stage_cost("answer", 2),  # só a leitura, já contida na `agent_checked`
            AGENT_CHECKED: stage_cost("answer", 3),  # a chamada inteira
            FLAT_DATED: stage_cost("answer", 1),
        }
    )


def test_with_no_consolidation_call_the_cost_per_consolidation_is_null(out):
    script = scripts("q1")
    script["extraction"], script["consolidation"] = script["extraction"][:1], []

    summary = run(make_dataset(make_question(sessions=1)), out, clients_for(script))

    assert summary["cost"]["consolidation_per_call"] is None
    assert "per consolidation call: n/a" in format_summary(summary)


# --- meta do O1 (D-E7-6) ------------------------------------------------------------------


def objective_of(out, labels_by_question):
    """Meta do O1; `labels_by_question`: id -> (`agent`, `agent_checked`, `flat_dated`)."""
    questions = [make_question(question_id) for question_id in labels_by_question]
    judge = {
        question_id: judge_reply(
            question_id, agent=agent, agent_checked=checked, flat_dated=flat_dated
        )
        for question_id, (agent, checked, flat_dated) in labels_by_question.items()
    }
    summary = run(
        make_dataset(*questions), out, clients_for(scripts(*labels_by_question, judge=judge))
    )
    return summary, format_summary(summary)


def test_the_objective_is_met_with_no_regression_and_as_many_correct_as_the_flat_dated(out):
    summary, table = objective_of(
        out,
        {
            "q1": ("correct", "correct", "correct"),  # igual
            "q2": ("wrong", "correct", "wrong"),  # melhorou
            "q3": ("wrong", "abstained", "correct"),  # outra mudança, sem `correct`
        },
    )

    assert summary["changes"] == {"improved": 1, "worsened": 0, "same": 1, "other": 1}
    assert summary["objective"] == {
        "worsened": 0,
        "agent_checked_correct": 2,
        "flat_dated_correct": 2,  # empate com a `flat_dated`: passa
        "parts": {"no_regression": True, "flat_dated": True},
        "met": True,
    }
    assert "Agent to agent_checked: 1 improved, 0 worsened, 1 same, 1 other change" in table
    assert "Objective O1: met (a: correct in agent that stopped being correct" in table
    assert "agent_checked correct 2 vs flat_dated correct 2)" in table


def test_one_regression_from_correct_fails_part_a_even_with_more_correct_than_flat_dated(out):
    summary, table = objective_of(
        out,
        {
            "q1": ("correct", "wrong", "wrong"),  # piorou
            "q2": ("wrong", "correct", "wrong"),
            "q3": ("wrong", "correct", "wrong"),
        },
    )

    assert summary["changes"]["worsened"] == 1
    assert summary["objective"]["parts"] == {"no_regression": False, "flat_dated": True}
    assert summary["objective"]["met"] is False
    assert "Objective O1: not met" in table


def test_one_correct_fewer_than_the_flat_dated_fails_part_b(out):
    summary, _ = objective_of(
        out,
        {
            "q1": ("wrong", "correct", "correct"),
            "q2": ("wrong", "wrong", "correct"),
        },
    )

    assert summary["objective"]["agent_checked_correct"] == 1
    assert summary["objective"]["flat_dated_correct"] == 2
    assert summary["objective"]["parts"] == {"no_regression": True, "flat_dated": False}
    assert summary["objective"]["met"] is False


def test_a_change_between_two_labels_that_are_not_correct_is_not_a_regression(out):
    summary, _ = objective_of(out, {"q1": ("wrong", "abstained", "wrong")})

    assert summary["changes"] == {"improved": 0, "worsened": 0, "same": 0, "other": 1}
    assert summary["objective"]["parts"]["no_regression"] is True


def test_heads_are_counted_when_the_answers_are_given_and_averaged_in_summary_and_table(out):
    summary = run(
        make_dataset(make_question("q1"), make_question("q2", sessions=1)),
        out,
        clients_for(
            {
                "extraction": [extraction_reply(OLD), extraction_reply(NEW), extraction_reply(OLD)],
                "consolidation": [LINK_2_TO_1, SUPERSEDE_2_OVER_1],
                "answer": [
                    {"answer": "S"},
                    *AGENT_TURNS,
                    {"answer": "F"},
                    {"answer": "S"},
                    scripted_turn("A"),
                    scripted_turn("A"),
                    {"answer": "F"},
                ],
                "judge": [judge_reply("q1"), judge_reply("q2")],
            }
        ),
    )

    assert (read_result(out, "q1")["heads"], read_result(out, "q2")["heads"]) == (1, 1)
    assert summary["heads_per_question"] == 1.0
    assert "Mean heads per question: 1.0" in format_summary(summary)


def test_the_summary_records_distractors_and_the_haystack_hash_and_the_table_shows_them(out):
    summary = run(make_dataset(make_question()), out, clients_for(scripts("q1")))

    assert (summary["distractors"], summary["haystack_sha256"]) == (0, None)
    assert "Distractors per question: 0\n" in format_summary(summary)


def test_the_table_shows_groups_conditions_tokens_calls_costs_objective_models_hash_and_date(out):
    summary = run(make_dataset(make_question()), out, clients_for(scripts("q1")))

    table = format_summary(summary)

    assert f"Dataset SHA-256: {SHA}" in table
    assert "Date: 2026-12-13T12:00:00+00:00" in table
    assert "extraction=claude-haiku-5-5, consolidation=claude-sonnet-5-5" in table
    assert "Questions: 1 (1 current value, 0 previous value, 0 abstention)" in table
    for group in ("current", "previous", "abstention"):
        assert f"Labels, {group} questions" in table
    assert re.search(r"^succession +1 +0 +0 +0$", table, flags=re.M)
    assert re.search(r"^agent +1 +0 +0 +0$", table, flags=re.M)
    assert re.search(r"^agent_checked +1 +0 +0 +0$", table, flags=re.M)
    assert re.search(r"^flat_dated +0 +1 +0 +0$", table, flags=re.M)
    assert (
        "Mean input tokens per answer: succession 100, agent 200, agent_checked 300, flat_dated 100"
        in table
    )
    assert "Calls: total 10, extraction 2, consolidation 2, answer 5, judge 1" in table
    assert (
        "Outcomes: merge 0, supersede 1, branch 0, late_event 0, new_root 1 (refusals: 0)" in table
    )
    assert f"total {summary['cost']['total']:.4f}" in table
    assert "Cost per event (extraction): US$ " in table
    assert "per question: US$ " in table
    assert "Cost per answer: succession US$ " in table
    assert "agent is the read phase, already inside agent_checked" in table
    assert "Objective O1: " in table
    for hidden in (
        "ANSWER-SUC",
        "ANSWER-AGENT",
        "ANSWER-AGENT-CHECKED",
        "swims",
        "EXPECTED-ANSWER-MARKER",
    ):  # sem conteúdo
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


def test_resuming_with_another_number_of_distractors_is_an_error_that_keeps_the_folder(tmp_path):
    out = tmp_path / "saida"
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    assert read_result(out)["distractors"] == 0
    before = (out / "q1" / RESULT_NAME).read_bytes()
    silent = clients_for({stage: [] for stage in STAGES})

    with pytest.raises(EvalError) as error:
        run(dataset, out, silent, haystack=write_haystack(tmp_path), distractors=2)

    assert str(error.value) == (
        "question q1 in --out was run with 0 distractors, not 2: use another --out"
    )
    assert total_calls(silent) == 0
    assert (out / "q1" / RESULT_NAME).read_bytes() == before
    assert (out / "q1" / "memory.db").is_file()


def test_a_result_json_without_distractors_is_redone(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    old = {key: value for key, value in read_result(out).items() if key != "distractors"}
    (out / "q1" / RESULT_NAME).write_text(json.dumps(old), encoding="utf-8")
    clients = clients_for(scripts("q1"))

    run(dataset, out, clients)

    assert total_calls(clients) == CALLS
    assert read_result(out)["distractors"] == 0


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


def test_a_result_json_of_the_old_format_is_redone(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    path = out / "q1" / RESULT_NAME
    old = {
        key: value for key, value in read_result(out).items() if key not in ("asks_for", "heads")
    }
    old["diagnostic"] = {"surface_has_obsolete": False, "surface_has_current": True}
    path.write_text(json.dumps(old), encoding="utf-8")
    clients = clients_for(scripts("q1"))

    run(dataset, out, clients)

    assert total_calls(clients) == CALLS
    assert "asks_for" in read_result(out)
    assert "diagnostic" not in read_result(out)


def test_a_result_json_without_agent_checked_is_an_error_and_is_not_migrated(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    path = out / "q1" / RESULT_NAME
    old = read_result(out)
    del old["conditions"][AGENT_CHECKED]
    path.write_text(json.dumps(old), encoding="utf-8")
    clients = clients_for(scripts("q1"))

    with pytest.raises(EvalError, match="question q1 in --out has a result.json from before the"):
        run(dataset, out, clients)

    assert total_calls(clients) == 0
    assert json.loads(path.read_text(encoding="utf-8")) == old  # a pasta fica como estava


def test_a_result_json_without_heads_is_redone(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    path = out / "q1" / RESULT_NAME
    old = {key: value for key, value in read_result(out).items() if key != "heads"}
    path.write_text(json.dumps(old), encoding="utf-8")
    clients = clients_for(scripts("q1"))

    run(dataset, out, clients)

    assert total_calls(clients) == CALLS
    assert read_result(out)["heads"] == 1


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


def test_without_question_ids_the_default_selection_runs_and_with_them_any_question_does(out):
    dataset = make_dataset(
        make_question("q1"), make_question("q2"), make_question("q3"), default=("q3", "q1")
    )

    summary = run(dataset, out, clients_for(scripts("q3", "q1")))
    assert summary["questions"]["total"] == 2
    assert sorted(path.name for path in out.iterdir()) == ["q1", "q3", SUMMARY_NAME]

    other = out.parent / "outra"  # `q2` está fora da seleção padrão e só entra por `--question-id`
    summary = run(dataset, other, clients_for(scripts("q2", "q1")), question_ids=["q2", "q1"])
    assert summary["questions"]["total"] == 2
    assert sorted(path.name for path in other.iterdir()) == ["q1", "q2", SUMMARY_NAME]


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
        LLMError("Anthropic API returned HTTP status 500"),  # 1.º turno do `agent`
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
    # sem `supersede`, as duas condições de texto recebem as mesmas `memory`
    calls = clients["answer"].calls
    ids = [
        re.findall(r"^\[(\d+)\]", calls[n]["messages"][0]["content"], flags=re.M) for n in (0, 4)
    ]
    assert ids[0] == ids[1] == ["1", "2"]


# --- distratores do `_s` (M6.4, D-E6-8) ---------------------------------------------------

# id -> (data, fala do usuário); `old` e `new` são a evidência; `d5` tem a data de `old`
S_SESSIONS = {
    "old": ("2023/05/02 (Tue) 07:15", "I swim 20 laps at the pool."),
    "new": ("2023/06/20 (Tue) 18:30", "I swim 40 laps at the pool now."),
    "d1": ("2023/06/25 (Sun) 10:00", "I play chess on Sundays."),
    "d2": ("2023/01/10 (Tue) 08:00", "I repaint the garage."),
    "d3": ("2023/03/15 (Wed) 09:30", "I adopted a cat."),
    "d5": ("2023/05/02 (Tue) 07:15", "I bake bread on Fridays."),
    "d6": ("2023/08/01 (Tue) 20:00", "I learn the cello."),
}


def write_haystack(tmp_path, question_id="q1"):
    record = {
        "question_id": question_id,
        "haystack_session_ids": list(S_SESSIONS),
        "haystack_dates": [date for date, _ in S_SESSIONS.values()],
        "haystack_sessions": [[{"role": "user", "content": t}] for _, t in S_SESSIONS.values()],
        "answer_session_ids": ["old", "new"],
    }
    path = tmp_path / "haystack_s.json"
    path.write_text(json.dumps([record]), "utf-8", newline="\n")
    return path


def stored_events(out, question_id="q1"):
    with Store.open(Layout(out / question_id)) as store:
        return store.db.conn.execute(
            "SELECT source, occurred_at FROM events ORDER BY id"
        ).fetchall()


def empty_clients():
    return {stage: FakeClient([]) for stage in STAGES}


def test_the_events_are_ingested_in_date_order_with_the_oracle_first_on_a_tie(tmp_path):
    out = tmp_path / "saida"
    path = write_haystack(tmp_path)
    # ordem esperada: d2, d3, old, d5 (empate com `old`), d1, d6; só `old` fala de natação
    order = ["d2", "d3", "old", "d5", "d1", "d6"]
    titles = {"d2": "Garage.", "d3": "Cat.", "d5": "Bread.", "d1": "Chess.", "d6": "Cello."}
    clients = {
        "extraction": FakeClient(
            [
                extraction_reply(OLD if item == "old" else (titles[item], [S_SESSIONS[item][1]]))
                for item in order
            ]
        ),
        "consolidation": FakeClient([{"links": []}] * 5),  # sem relação: nenhuma decisão
        "answer": FakeClient(
            [{"answer": "S"}, scripted_turn("A"), scripted_turn("A"), {"answer": "F"}]
        ),
        "judge": FakeClient([judge_reply("q1")]),
    }

    summary = run(
        make_dataset(make_question(sessions=1)), out, clients, haystack=path, distractors=5
    )

    assert [source.removeprefix("longmemeval:") for source, _ in stored_events(out)] == order
    assert summary["distractors"] == 5
    assert summary["haystack_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert "Distractors per question: 5 (haystack SHA-256: " in format_summary(summary)


def test_n_zero_ingests_exactly_the_oracle_events_in_their_order(tmp_path):
    out = tmp_path / "saida"
    clients = clients_for(scripts("q1"))

    summary = run(make_dataset(make_question()), out, clients)

    assert stored_events(out) == [
        ("longmemeval:old", "2023-05-02T07:15:00"),
        ("longmemeval:new", "2023-06-20T18:30:00"),
    ]
    assert total_calls(clients) == CALLS
    assert (summary["distractors"], summary["haystack_sha256"]) == (0, None)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"distractors": 2}, "--distractors needs --haystack"),
        ({"distractors": -1}, "--distractors must be zero or a positive number"),
        ({"haystack": True}, "--haystack is only used with --distractors above zero"),
    ],
)
def test_a_bad_combination_of_haystack_and_distractors_is_refused_before_any_call(
    tmp_path, kwargs, message
):
    out = tmp_path / "saida"
    clients = empty_clients()
    if kwargs.get("haystack"):
        kwargs = {"haystack": write_haystack(tmp_path)}

    with pytest.raises(EvalError, match=message):
        run(make_dataset(make_question(sessions=1)), out, clients, **kwargs)

    assert total_calls(clients) == 0
    assert not out.exists()


@pytest.mark.parametrize(
    ("question_id", "distractors", "message"),
    [
        ("outra", 1, "not found in the haystack file: q1"),  # pergunta ausente do `_s`
        ("q1", 6, "5 candidate distractor sessions; 6 are needed"),  # menos candidatas que N
    ],
)
def test_a_question_missing_from_the_haystack_or_with_too_few_candidates_is_refused_before_any_call(
    tmp_path, question_id, distractors, message
):
    out = tmp_path / "saida"
    clients = empty_clients()
    path = write_haystack(tmp_path, question_id)

    with pytest.raises(DatasetError, match=message):
        run(
            make_dataset(make_question(sessions=1)),
            out,
            clients,
            haystack=path,
            distractors=distractors,
        )

    assert total_calls(clients) == 0
    assert not out.exists()
