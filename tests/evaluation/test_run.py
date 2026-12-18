"""Execução e relatório da E5b/E7/E8 (PRD E5b, §5.7; PRD E7, §5.4; PRD E8, §5.5): `FakeClient`."""

import hashlib
import json
import math
import re
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from llm_memory.consolidation.candidates import SEARCH_THRESHOLD
from llm_memory.evaluation.answer import (
    AGENT,
    AGENT_CHECKED,
    AGENT_PLAIN,
    ALL_CONDITIONS,
    COMPACTED,
    CONDITIONS,
    FLAT_DATED,
    FLAT_LIMIT,
    RAG,
    RAW_TRUNCATED,
    SCALE_CONDITIONS,
    SYSTEM_FLAT_DATED,
    SYSTEM_HISTORY,
    estimate_tokens,
)
from llm_memory.evaluation.compaction import SUMMARY_MAX, SUMMARY_PROMPT
from llm_memory.evaluation.dataset import (
    Dataset,
    DatasetError,
    EvidenceTurn,
    Question,
    SessionEvent,
)
from llm_memory.evaluation.judge import SYSTEM, assignment
from llm_memory.evaluation.pricing import PricingError, cost_usd
from llm_memory.evaluation.rate_limit import RATE_LIMIT_MAX_WAIT, RATE_LIMIT_RETRIES
from llm_memory.evaluation.run import (
    GROWTH_LIMIT,
    GROWTH_WINDOW,
    RESULT_NAME,
    STAGES,
    SUMMARY_NAME,
    CostCeilingError,
    EvalError,
    _by_heads,
    _growth,
    format_summary,
    run_eval,
)
from llm_memory.harness import MAX_CHECK_TURNS, MAX_TURNS
from llm_memory.llm import FakeClient, LLMError, LLMRateLimitError, scripted_turn
from llm_memory.storage import Layout, Store
from llm_memory.storage.check import check as check_storage

# as seis condições da E9: a `rag` (E11) tem testes próprios
SIX_CONDITIONS = tuple(c for c in ALL_CONDITIONS if c != RAG)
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
# 2 de extração, 2 de consolidação (só o 2.º event tem candidato), 7 de leitura (as duas chamadas
# do *harness*, `agent_plain` e `agent`/`agent_checked`, de 2 turnos de leitura e 1 de conferência
# cada, e `flat_dated`) e 1 de juiz
CALLS = 12
CALLS_BY_STAGE = [2, 2, 7, 1]  # cada chamada do *harness* (3 turnos) conta uma vez
PLAIN_TURNS = [  # leitura (2 turnos) e conferência (1 turno) da `agent_plain`
    scripted_turn(tool_calls=[("open_memory", {"id": 2})]),
    scripted_turn("ANSWER-PLAIN-INITIAL"),
    scripted_turn("ANSWER-PLAIN"),
]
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
    agent_plain="correct",
    agent="correct",
    agent_checked="correct",
    flat_dated="other_version",
    asks="current",
):
    labels = {
        AGENT_PLAIN: agent_plain,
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


def scripts(*question_ids, judge=None, agent=None, plain=None) -> dict[str, list]:
    """Respostas das 12 chamadas por pergunta com duas sessões, agrupadas por estágio."""
    script: dict[str, list] = {stage: [] for stage in STAGES}
    for question_id in question_ids:
        script["extraction"] += [extraction_reply(OLD), extraction_reply(NEW)]
        script["consolidation"] += [LINK_2_TO_1, SUPERSEDE_2_OVER_1]
        script["answer"] += [*(plain or PLAIN_TURNS), *(agent or AGENT_TURNS)]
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


# --- as doze chamadas por pergunta ---------------------------------------------------------


def test_a_question_with_two_sessions_makes_exactly_12_calls_to_the_llm(out):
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
        "tools",  # harness sem `triggers` (`agent_plain`), leitura, turno 1
        "tools",  # leitura, turno 2
        "tools",  # conferência (a resposta conferida é a `agent_plain`)
        "tools",  # harness com `triggers`, leitura, turno 1
        "tools",  # leitura, turno 2
        "tools",  # conferência (a mesma chamada dá `agent` e `agent_checked`)
        ["answer"],  # flat_dated
        ["label_a", "label_b", "label_c", "label_d", "asks_for"],
    ]


def test_a_question_with_one_session_makes_none_to_the_consolidation(out):
    script = scripts("q1")
    script["extraction"], script["consolidation"] = script["extraction"][:1], []
    clients = clients_for(script)

    run(make_dataset(make_question(sessions=1)), out, clients)

    assert [len(clients[stage].calls) for stage in STAGES] == [1, 0, 7, 1]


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


def test_agent_plain_gets_list_heads_without_triggers_and_agent_with_them(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    calls = clients["answer"].calls
    plain, agent = calls[0]["messages"][0]["content"], calls[3]["messages"][0]["content"]
    assert '"title": "The user swims 40 laps."' in plain
    assert '"triggers"' not in plain
    assert '"triggers"' in agent
    assert calls[0]["system"] == calls[3]["system"]  # o mesmo *harness*, só o `list_heads` muda


def test_flat_dated_gets_the_superseded_memory_too_with_dates(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    calls = clients["answer"].calls
    flat_dated = calls[6]["messages"][0]["content"]
    assert "[1] (2023-05-02) The user swims 20 laps." in flat_dated
    assert "[2] (2023-06-20) The user swims 40 laps." in flat_dated
    assert calls[6]["system"] == SYSTEM_FLAT_DATED


def test_flat_dated_gets_every_extracted_memory_once_including_the_merged_one(out):
    script = scripts("q1")
    script["consolidation"] = [
        LINK_2_TO_1,
        {"decisions": [{"memory": "2", "outcome": "merge", "target": "1"}]},
    ]
    clients = clients_for(script)

    run(make_dataset(make_question()), out, clients)

    calls = clients["answer"].calls
    flat_dated = calls[6]["messages"][0]["content"]
    assert flat_dated.count("[1] (2023-05-02) The user swims 20 laps.") == 1
    assert (
        flat_dated.count("[2] (2023-06-20) The user swims 40 laps.") == 1
    )  # `merged`, mas extraída
    assert read_result(out)["decisions"] == [[1, "new_root", None], [2, "merge", 1]]


def test_the_reader_never_receives_the_evidence_or_the_expected_answer(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    for call in clients["answer"].calls:  # as quatro condições, inclusive os turnos do *harness*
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
    for answer in ("ANSWER-PLAIN", "ANSWER-AGENT", "ANSWER-AGENT-CHECKED", "ANSWER-FLAT"):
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
        AGENT_PLAIN: ("ANSWER-PLAIN", "correct", 3),  # a chamada inteira; só a conferida é julgada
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
    for name in (AGENT_PLAIN, AGENT_CHECKED):
        checked = result["conditions"][name]
        assert checked["limit"] is None
        assert checked["read"] == {"turns": 2, "tool_calls": [["open_memory", 2]]}
        assert checked["check"] == {"turns": 1, "tool_calls": []}
    assert "ANSWER-PLAIN-INITIAL" not in json.dumps(result)  # a inicial da `agent_plain` não conta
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
    # a leitura do `agent` está dentro da `agent_checked`: a etapa e a pergunta contam uma vez, e a
    # `agent_plain` entra com a chamada inteira
    assert result["stages"]["answer"]["cost_usd"] == pytest.approx(
        sum(found["cost_usd"] for name, found in result["conditions"].items() if name != AGENT)
    )
    assert result["cost_usd"] == pytest.approx(
        sum(stage_cost(stage, n) for stage, n in zip(STAGES, CALLS_BY_STAGE, strict=True))
    )


def test_per_event_records_the_usage_and_cost_of_each_event_and_adds_up_to_the_stages(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    result = read_result(out)
    per_event = result["per_event"]
    assert [item["event_id"] for item in per_event] == result["event_ids"] == [1, 2]
    assert all(
        item.keys() == {"event_id", "heads_before", "extraction", "consolidation"}
        for item in per_event
    )
    # 1 chamada de extração por `event`; as 2 da `consolidation` (ligação e decisão) são do 2.º
    for stage, calls in (("extraction", [1, 1]), ("consolidation", [0, 2])):
        found = [item[stage] for item in per_event]
        assert [usage["calls"] for usage in found] == calls
        assert [usage["input_tokens"] for usage in found] == [100 * n for n in calls]
        assert [usage["output_tokens"] for usage in found] == [10 * n for n in calls]
        for name in ("calls", "input_tokens", "output_tokens", "cost_usd"):
            assert sum(usage[name] for usage in found) == pytest.approx(
                result["stages"][stage][name]
            )
        assert [usage["cost_usd"] for usage in found] == pytest.approx(
            [stage_cost(stage, n) for n in calls]
        )


def growth_result(costs, *, heads_from=SEARCH_THRESHOLD + 1, question_id="q1"):
    """`result` mínimo: um `event` por custo, com `head`s a partir de `heads_from`."""
    return {
        "question_id": question_id,
        "per_event": [
            {"heads_before": heads_from + n, "consolidation": {"cost_usd": cost}}
            for n, cost in enumerate(costs)
        ],
    }


def test_the_growth_ratio_is_the_last_window_over_the_first_one_above_the_search_threshold():
    below = [{"heads_before": n, "consolidation": {"cost_usd": 99.0}} for n in range(5)]
    above = growth_result([1.0] * GROWTH_WINDOW + [9.0] * 10 + [2.0] * GROWTH_WINDOW)
    above["per_event"] = [*below, *above["per_event"]]  # os `event`s sem busca não entram

    growth = _growth(above)

    assert growth["events_above_threshold"] == 2 * GROWTH_WINDOW + 10
    assert (growth["first_mean"], growth["last_mean"]) == (1.0, 2.0)
    assert growth["ratio"] == 2.0
    assert growth["within_limit"] is False
    assert _growth(growth_result([1.0] * 60 + [GROWTH_LIMIT] * 40))["within_limit"] is True


def test_the_threshold_is_exclusive_and_below_100_events_above_it_the_ratio_is_not_measured():
    at_threshold = growth_result(
        [1.0] * 100, heads_from=SEARCH_THRESHOLD
    )  # o 1.º tem exatamente 60
    assert _growth(at_threshold)["events_above_threshold"] == 99
    assert _growth(at_threshold)["ratio"] is None
    exact = growth_result([1.0] * 100)
    assert _growth(exact)["ratio"] == 1.0  # 100 `event`s: a janela inicial e a final não se cruzam
    assert _growth(growth_result([]))["ratio"] is None


def test_a_zero_cost_in_the_first_events_leaves_the_ratio_not_measured():
    growth = _growth(growth_result([0.0] * GROWTH_WINDOW + [1.0] * GROWTH_WINDOW))

    assert (growth["first_mean"], growth["last_mean"]) == (0.0, 1.0)
    assert (growth["ratio"], growth["within_limit"]) == (None, None)


def test_the_cost_by_heads_has_five_bands_with_inclusive_limits():
    heads = [0, 60, 61, 300, 301, 600, 601, 900, 901, 5000]
    per_event = [
        {"heads_before": n, "consolidation": {"cost_usd": float(i), "input_tokens": 10 * i}}
        for i, n in enumerate(heads)
    ]

    bands = _by_heads(per_event)

    assert [band["band"] for band in bands] == ["0-60", "61-300", "301-600", "601-900", "901+"]
    assert [band["events"] for band in bands] == [2, 2, 2, 2, 2]
    assert [band["cost_per_event"] for band in bands] == [0.5, 2.5, 4.5, 6.5, 8.5]
    assert [band["input_tokens_per_event"] for band in bands] == [5, 25, 45, 65, 85]
    empty = _by_heads(per_event[:2])
    assert [band["events"] for band in empty] == [2, 0, 0, 0, 0]
    assert empty[4]["cost_per_event"] is None


def test_the_table_says_the_growth_was_not_measured_below_100_events_above_the_threshold(out):
    summary = run(make_dataset(make_question()), out, clients_for(scripts("q1")))

    assert summary["consolidation_cost_growth"]["by_question"] == [
        {
            "question_id": "q1",
            "events_above_threshold": 0,
            "first_mean": None,
            "last_mean": None,
            "ratio": None,
            "within_limit": None,
        }
    ]
    table = format_summary(summary)
    assert "  q1: not measured (0 events above 60 heads, needs at least 100)" in table
    assert "0-60: 2, US$ 0.0" in table
    assert "61-300: 0, n/a, n/a" in table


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
                "q1": judge_reply("q1", agent_plain="correct", agent="correct", flat_dated="wrong"),
                "q2": judge_reply(
                    "q2", agent_plain="other_version", agent="wrong", asks="previous"
                ),
                "q3": judge_reply("q3", agent="other_version", flat_dated="correct"),
                # `asks_for` não conta na `_abs`: o grupo é `abstention`
                "q4_abs": judge_reply(
                    "q4_abs",
                    agent_plain="abstained",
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
        AGENT_PLAIN: {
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
    assert summary["changes"] == {
        "agent_plain_to_agent": {"improved": 0, "worsened": 1, "same": 2, "other": 1},
        "agent_to_agent_checked": {"improved": 2, "worsened": 0, "same": 2, "other": 0},
    }
    assert summary["outcomes"] == {**NO_OUTCOMES, "supersede": 4, "new_root": 4}
    assert summary["refusals"] == 0
    assert (summary["paraphrase_triggers"], summary["discarded_memories"]) == (0, 0)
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
    # *tokens* de entrada médios por resposta: o `agent` gasta 2 turnos de 100 e a conferida, 3; a
    # `agent_plain` é uma chamada inteira de 3 turnos
    assert summary["input_tokens_per_answer"] == {
        AGENT_PLAIN: 300,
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
            AGENT_PLAIN: stage_cost("answer", 3),  # chamada própria, contada uma vez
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


# --- meta do O1 (D-E8-8) ------------------------------------------------------------------


def objective_of(out, labels_by_question):
    """Meta do O1; `labels_by_question`: id -> (`agent_plain`, `agent`, `agent_checked`)."""
    questions = [make_question(question_id) for question_id in labels_by_question]
    judge = {
        question_id: judge_reply(question_id, agent_plain=plain, agent=agent, agent_checked=checked)
        for question_id, (plain, agent, checked) in labels_by_question.items()
    }
    summary = run(
        make_dataset(*questions), out, clients_for(scripts(*labels_by_question, judge=judge))
    )
    return summary, format_summary(summary)


def test_the_objective_is_met_in_a_tie_with_no_regression(out):
    summary, table = objective_of(
        out,
        {
            "q1": ("correct", "correct", "correct"),  # igual
            "q2": ("wrong", "wrong", "correct"),  # a conferência melhorou
            "q3": ("wrong", "abstained", "wrong"),  # outra mudança, sem `correct`
        },
    )

    assert summary["changes"] == {
        "agent_plain_to_agent": {"improved": 0, "worsened": 0, "same": 2, "other": 1},
        "agent_to_agent_checked": {"improved": 1, "worsened": 0, "same": 1, "other": 1},
    }
    assert summary["objective"] == {
        "worsened": 0,
        "agent_plain_correct": 1,
        "agent_correct": 1,  # empate com a `agent_plain`: passa
        "parts": {"agent_at_least_plain": True, "no_regression": True},
        "met": True,
    }
    assert "Agent_plain to agent: 0 improved, 0 worsened, 2 same, 1 other change" in table
    assert "Agent to agent_checked: 1 improved, 0 worsened, 1 same, 1 other change" in table
    assert "Objective O1: met (a: agent correct 1 vs agent_plain correct 1" in table
    assert "stopped being correct in agent 0, limit 0)" in table


def test_one_regression_fails_part_b_even_with_more_correct_than_agent_plain(out):
    summary, table = objective_of(
        out,
        {
            "q1": ("correct", "wrong", "wrong"),  # piorou
            "q2": ("wrong", "correct", "correct"),
            "q3": ("wrong", "correct", "correct"),
        },
    )

    assert summary["changes"]["agent_plain_to_agent"]["worsened"] == 1
    assert summary["objective"]["parts"] == {"agent_at_least_plain": True, "no_regression": False}
    assert summary["objective"]["met"] is False
    assert "Objective O1: not met" in table


def test_agent_below_agent_plain_fails_part_a(out):
    summary, _ = objective_of(
        out,
        {
            "q1": ("correct", "wrong", "correct"),
            "q2": ("correct", "correct", "correct"),
        },
    )

    assert summary["objective"]["agent_plain_correct"] == 2
    assert summary["objective"]["agent_correct"] == 1
    assert summary["objective"]["parts"] == {"agent_at_least_plain": False, "no_regression": False}
    assert summary["objective"]["met"] is False


def test_the_regression_of_agent_checked_does_not_count_in_the_objective(out):
    summary, _ = objective_of(out, {"q1": ("wrong", "correct", "wrong")})

    assert summary["changes"]["agent_to_agent_checked"]["worsened"] == 1
    assert summary["objective"]["met"] is True


def test_a_change_between_two_labels_that_are_not_correct_is_not_a_regression(out):
    summary, _ = objective_of(out, {"q1": ("wrong", "abstained", "wrong")})

    assert summary["changes"]["agent_plain_to_agent"] == {
        "improved": 0,
        "worsened": 0,
        "same": 0,
        "other": 1,
    }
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
                    *PLAIN_TURNS,
                    *AGENT_TURNS,
                    {"answer": "F"},
                    *[scripted_turn("A")] * 4,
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
    assert re.search(r"^agent_plain +1 +0 +0 +0$", table, flags=re.M)
    assert re.search(r"^agent +1 +0 +0 +0$", table, flags=re.M)
    assert re.search(r"^agent_checked +1 +0 +0 +0$", table, flags=re.M)
    assert re.search(r"^flat_dated +0 +1 +0 +0$", table, flags=re.M)
    assert (
        "Mean input tokens per answer: agent_plain 300, agent 200, agent_checked 300, "
        "flat_dated 100" in table
    )
    assert "Calls: total 12, extraction 2, consolidation 2, answer 7, judge 1" in table
    assert (
        "Outcomes: merge 0, supersede 1, branch 0, late_event 0, new_root 1 (refusals: 0)" in table
    )
    assert "Extraction: 0 triggers marked as paraphrase, 0 memories discarded" in table
    assert f"total {summary['cost']['total']:.4f}" in table
    assert "Cost per event (extraction): US$ " in table
    assert "per question: US$ " in table
    assert "Cost per answer: agent_plain US$ " in table
    assert (
        "agent_plain is its own call; agent is the read phase, already inside agent_checked"
        in table
    )
    assert "Objective O1: " in table
    for hidden in (
        "ANSWER-PLAIN",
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


def test_a_result_json_in_the_e7_format_is_an_error_and_is_not_migrated(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    path = out / "q1" / RESULT_NAME
    old = read_result(out)
    old["conditions"] = {  # E7: `succession`, `agent`, `agent_checked` e `flat_dated`
        "succession": old["conditions"][AGENT_PLAIN],
        **{name: found for name, found in old["conditions"].items() if name != AGENT_PLAIN},
    }
    path.write_text(json.dumps(old), encoding="utf-8")
    clients = clients_for(scripts("q1"))

    with pytest.raises(EvalError, match="question q1 in --out has a result.json in the E7 format"):
        run(dataset, out, clients)

    assert total_calls(clients) == 0
    assert json.loads(path.read_text(encoding="utf-8")) == old  # a pasta fica como estava


def test_a_result_json_without_the_paraphrase_counts_is_an_error_and_is_not_migrated(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    path = out / "q1" / RESULT_NAME
    old = {
        key: value
        for key, value in read_result(out).items()
        if key not in ("paraphrase_triggers", "discarded_memories")
    }
    path.write_text(json.dumps(old), encoding="utf-8")
    clients = clients_for(scripts("q1"))

    with pytest.raises(EvalError, match="question q1 in --out has a result.json from before the"):
        run(dataset, out, clients)

    assert total_calls(clients) == 0
    assert json.loads(path.read_text(encoding="utf-8")) == old


def test_marked_triggers_and_discarded_memories_are_counted_by_question_and_in_the_summary(out):
    marked = {"title": OLD[0], "description": "invented words", "excerpts": OLD[1]}
    discarded = {"title": "Other fact.", "description": "Other", "excerpts": ["not in the text"]}
    script = scripts("q1")
    script["extraction"] = [{"memories": [marked, discarded]}] * 3 + [extraction_reply(NEW)]
    clients = clients_for(script)

    summary = run(make_dataset(make_question()), out, clients)

    result = read_result(out)
    assert result["memory_ids"] == [[1], [2]]  # a marcada foi gravada; a recusada, não
    assert (result["paraphrase_triggers"], result["discarded_memories"]) == (1, 1)
    assert (summary["paraphrase_triggers"], summary["discarded_memories"]) == (1, 1)
    assert "Extraction: 1 triggers marked as paraphrase, 1 memories discarded" in format_summary(
        summary
    )
    with Store.open(Layout(out / "q1")) as store:
        assert [store.triggers_of(i)[0].paraphrase for i in (1, 2)] == [True, False]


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
        *PLAIN_TURNS,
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
    # sem `supersede`, a `flat_dated` recebe as duas `memory`, ambas `head`
    flat_dated = clients["answer"].calls[6]["messages"][0]["content"]
    assert re.findall(r"^\[(\d+)\]", flat_dated, flags=re.M) == ["1", "2"]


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
        "answer": FakeClient([*[scripted_turn("A")] * 4, {"answer": "F"}]),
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


# --- M9.4: avaliação em escala (PRD E9, §5.5) ----------------------------------------------

RAN = (AGENT_PLAIN, AGENT, AGENT_CHECKED)  # as condições que rodam com `flat_dated` `not_run`


def scripts_without_flat(*question_ids):
    """Como `scripts`, sem a chamada de `flat_dated` e com o juiz julgando só as três respostas."""
    script = scripts(*question_ids)
    script["answer"] = [reply for reply in script["answer"] if reply != {"answer": "ANSWER-FLAT"}]
    labels = ["label_a", "label_b", "label_c"]
    script["judge"] = [
        {**dict.fromkeys(labels, "correct"), "asks_for": "current"} for _ in question_ids
    ]
    return script


def big_question(question_id="q1"):
    """Duas sessões longas; a extração cita o texto inteiro, e o contexto de `flat_dated` cresce."""
    text = "I swim 20 laps at the pool. " * 300
    events = tuple(
        SessionEvent(f"{text}{n}", f"2023-0{n}-02T07:15:00", f"longmemeval:s{n}") for n in (5, 6)
    )
    return replace(make_question(question_id), events=events), text


def test_result_json_records_the_raw_context_the_sessions_the_heads_and_the_cost_by_condition(out):
    question = make_question()
    clients = clients_for(scripts("q1"))

    run(make_dataset(question), out, clients)

    result = read_result(out)
    chars = sum(len(event.text) for event in question.events)
    assert result["raw_context"] == {"chars": chars, "tokens": math.ceil(chars / 3)}
    assert result["session_ids"] == ["old", "new"]
    assert result["heads"] == 1
    assert (result["full_sessions"], result["sample_sessions"]) == (False, None)
    for condition in CONDITIONS:
        found = result["conditions"][condition]
        assert found["status"] == "answered"
        assert found["cost_usd"] == pytest.approx(
            cost_usd(MODELS["answer"], found["input_tokens"], found["output_tokens"])
        )
    assert result["conditions"][FLAT_DATED]["estimated_tokens"] > 0


def test_flat_dated_above_the_limit_is_not_run_and_makes_no_call(out):
    clients = clients_for(scripts_without_flat("q1"))  # sem resposta para a chamada: erro se houver

    run(make_dataset(make_question()), out, clients, flat_limit=1)

    flat = read_result(out)["conditions"][FLAT_DATED]
    assert flat["status"] == "not_run"
    assert flat["answer"] is None
    assert flat["label"] is None
    assert (flat["calls"], flat["input_tokens"], flat["output_tokens"], flat["cost_usd"]) == (
        0,
        0,
        0,
        0.0,
    )
    assert flat["estimated_tokens"] > 1
    assert len(clients["answer"].calls) == 6  # só as duas chamadas do *harness*
    assert read_result(out)["stages"]["answer"]["calls"] == 6  # `agent_plain` e `agent_checked`


def test_flat_dated_runs_at_the_limit_and_is_not_run_one_token_above_it(tmp_path):
    dataset = make_dataset(make_question())
    run(dataset, tmp_path / "ref", clients_for(scripts("q1")))
    estimated = read_result(tmp_path / "ref")["conditions"][FLAT_DATED]["estimated_tokens"]

    at_limit = clients_for(scripts("q1"))
    run(dataset, tmp_path / "at", at_limit, flat_limit=estimated)
    below = clients_for(scripts_without_flat("q1"))
    run(dataset, tmp_path / "below", below, flat_limit=estimated - 1)

    assert read_result(tmp_path / "at")["conditions"][FLAT_DATED]["status"] == "answered"
    assert read_result(tmp_path / "below")["conditions"][FLAT_DATED]["status"] == "not_run"


def test_the_default_flat_limit_is_200_thousand_tokens_estimated_as_characters_over_3():
    assert FLAT_LIMIT == 200_000
    assert estimate_tokens("x" * 600_000) == 200_000
    assert estimate_tokens("x" * 600_001) == 200_001


def test_the_judge_gets_only_the_conditions_that_ran_under_labels_a_to_c(out):
    clients = clients_for(scripts_without_flat("q1"))

    run(make_dataset(make_question()), out, clients, flat_limit=1)

    (call,) = clients["judge"].calls
    content = call["messages"][0]["content"]
    for answer in ("ANSWER-PLAIN", "ANSWER-AGENT", "ANSWER-AGENT-CHECKED"):
        assert answer in content
    assert "Answer C: " in content
    assert "Answer D" not in content
    assert "None" not in content
    assert "three candidate answers A, B and C" in call["system"]
    assert list(call["schema"]["properties"]) == ["label_a", "label_b", "label_c", "asks_for"]
    # os rótulos A, B e C seguem a ordem sorteada pelo `question_id` entre as que rodaram
    texts = {
        AGENT_PLAIN: "ANSWER-PLAIN",
        AGENT: "ANSWER-AGENT",
        AGENT_CHECKED: "ANSWER-AGENT-CHECKED",
    }
    lines = [line for line in content.splitlines() if line.startswith("Answer ")]
    assert lines == [
        f"Answer {letter}: {texts[condition]}"
        for letter, condition in zip("ABC", assignment("q1", RAN), strict=True)
    ]
    labels = read_result(out)["conditions"]
    assert [labels[c]["label"] for c in RAN] == ["correct"] * 3
    assert labels[FLAT_DATED]["label"] is None


def test_the_four_condition_draw_and_judge_text_are_those_of_e8(out):
    clients = clients_for(scripts("q1"))

    run(make_dataset(make_question()), out, clients)

    (call,) = clients["judge"].calls
    assert call["system"] == SYSTEM
    assert "four candidate answers A, B, C and D" in call["system"]
    assert assignment("q1") == assignment("q1", CONDITIONS)


def test_the_summary_counts_not_run_apart_and_averages_only_what_ran(out):
    big, text = big_question("q-big")
    small = make_question("q-small")
    big_reply = extraction_reply((OLD[0], [text]))  # a mesma citação nas duas sessões
    script = scripts("q-small", "q-big")
    # q-small usa o roteiro de 2 sessões; q-big também, com a citação longa na extração
    script["extraction"][2:] = [big_reply, extraction_reply((NEW[0], [text]))]
    script["judge"][0] = judge_reply("q-small")
    script["judge"][1] = {
        "label_a": "wrong",
        "label_b": "wrong",
        "label_c": "wrong",
        "asks_for": "current",
    }
    script["answer"] = [r for i, r in enumerate(script["answer"]) if i != len(script["answer"]) - 1]
    clients = clients_for(script)
    # o limite fica entre as duas estimativas: a pequena roda e a grande não
    probe = make_dataset(small)
    run(probe, out.parent / "probe", clients_for(scripts("q-small")))
    small_tokens = read_result(out.parent / "probe", "q-small")["conditions"][FLAT_DATED][
        "estimated_tokens"
    ]

    summary = run(make_dataset(small, big), out, clients, flat_limit=small_tokens)

    assert read_result(out, "q-small")["conditions"][FLAT_DATED]["status"] == "answered"
    assert read_result(out, "q-big")["conditions"][FLAT_DATED]["status"] == "not_run"
    assert summary["not_run"] == {c: int(c == FLAT_DATED) for c in CONDITIONS}
    assert summary["flat_limit"] == small_tokens
    # `flat_dated` fica sem a pergunta `not_run`: `other_version` de uma só; nenhum `wrong` dela
    group = summary["labels"][FLAT_DATED]["current"]
    assert group == {"correct": 0, "other_version": 1, "wrong": 0, "abstained": 0}
    assert summary["input_tokens_per_answer"][FLAT_DATED] == 100  # só a que rodou
    assert summary["cost"]["per_answer"][FLAT_DATED] == pytest.approx(stage_cost("answer", 1))
    assert summary["labels"][AGENT_PLAIN]["current"]["wrong"] == 1  # as outras contam as duas
    table = format_summary(summary)
    assert f"Not run (message above {small_tokens} estimated tokens): flat_dated 1" in table


def test_the_summary_and_the_table_say_when_nothing_was_not_run(out):
    summary = run(make_dataset(make_question()), out, clients_for(scripts("q1")))

    assert summary["not_run"] == dict.fromkeys(CONDITIONS, 0)
    assert "Not run: none" in format_summary(summary)


def test_the_summary_averages_sessions_and_raw_context_and_shows_the_session_option(out):
    question = make_question()
    chars = sum(len(event.text) for event in question.events)

    summary = run(make_dataset(question), out, clients_for(scripts("q1")))

    assert summary["sessions_per_question"] == 2
    assert summary["raw_context_per_question"] == {"chars": chars, "tokens": math.ceil(chars / 3)}
    assert (summary["full_sessions"], summary["sample_sessions"]) == (False, None)
    table = format_summary(summary)
    assert "Sessions: user turns only, all sessions" in table
    assert f"Mean sessions per question: 2.0; raw context per question: {chars} characters" in table
    whole = replace(make_dataset(question), full_sessions=True, sample_sessions=2)
    done = format_summary(run(whole, out.parent / "second", clients_for(scripts("q1"))))
    assert "Sessions: whole (User/Assistant), sample of 2 per question" in done


@pytest.mark.parametrize(
    "key",
    ["session_ids", "raw_context", "full_sessions", "sample_sessions", "compaction", "per_event"],
)
def test_a_result_json_of_the_format_before_the_scale_is_an_error_and_is_not_migrated(out, key):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    path = out / "q1" / RESULT_NAME
    old = {name: value for name, value in read_result(out).items() if name != key}
    path.write_text(json.dumps(old), encoding="utf-8")
    clients = clients_for(scripts("q1"))

    with pytest.raises(EvalError, match="question q1 in --out has a result.json from before the"):
        run(dataset, out, clients)

    assert total_calls(clients) == 0
    assert json.loads(path.read_text(encoding="utf-8")) == old


def test_resuming_with_another_session_option_is_an_error_that_keeps_the_folder(out):
    question = make_question()
    run(make_dataset(question), out, clients_for(scripts("q1")))
    before = read_result(out)
    clients = clients_for(scripts("q1"))

    for other in (
        replace(make_dataset(question), full_sessions=True),
        replace(make_dataset(question), sample_sessions=2),
    ):
        with pytest.raises(EvalError, match="was run with another session option"):
            run(other, out, clients)

    assert total_calls(clients) == 0
    assert read_result(out) == before


@pytest.mark.parametrize("option", [{"full_sessions": True}, {"sample_sessions": 3}])
def test_the_session_options_do_not_combine_with_distractors_and_nothing_is_created(
    tmp_path, out, option
):
    clients = clients_for(scripts("q1"))
    dataset = replace(make_dataset(make_question()), **option)

    with pytest.raises(EvalError, match="--distractors cannot be combined with"):
        run(dataset, out, clients, haystack=tmp_path / "s.json", distractors=1)

    assert total_calls(clients) == 0
    assert not out.exists()


# --- M9.5: compacted e raw_truncated, o custo da compactação e o teto -----------------------
WINDOW = 30  # *tokens*: as duas sessões (18 e 19) juntas dão 37 e passam; cada uma sozinha cabe
SCALE = (COMPACTED, RAW_TRUNCATED)


def scale_scripts(*question_ids):
    """Como `scripts`, com as duas condições novas: o resumo (consolidação), as respostas e o juiz
    com seis rótulos (`compacted` wrong, `raw_truncated` abstained, as outras correct)."""
    script: dict[str, list] = {stage: [] for stage in STAGES}
    for question_id in question_ids:
        one = scripts(question_id)
        script["extraction"] += one["extraction"]
        script["consolidation"] += [*one["consolidation"], {"summary": "SUMMARY-1"}]
        script["answer"] += [
            *one["answer"],
            {"answer": "ANSWER-COMPACTED"},
            {"answer": "ANSWER-RAW"},
        ]
        given = {COMPACTED: "wrong", RAW_TRUNCATED: "abstained"}
        order = assignment(question_id, SIX_CONDITIONS)
        script["judge"].append(
            {
                **{
                    f"label_{letter}": given.get(c, "correct")
                    for letter, c in zip("abcdef", order, strict=True)
                },
                "asks_for": "current",
            }
        )
    return script


def run_scale(out, clients, **kwargs):
    return run(
        make_dataset(make_question()),
        out,
        clients,
        conditions=SIX_CONDITIONS,
        compact_at=WINDOW,
        **kwargs,
    )


def spent_before_the_summary(result):
    """O que a pergunta já gastou quando a `compacted` vai resumir: tudo menos o resumo, as duas
    respostas novas e o juiz."""
    cost = (
        result["cost_usd"]
        - result["compaction"]["cost_usd"]
        - result["stages"]["judge"]["cost_usd"]
    )
    return cost - sum(result["conditions"][c]["cost_usd"] for c in SCALE)


def test_the_scale_conditions_run_after_the_four_and_the_summary_goes_to_the_consolidation(out):
    clients = clients_for(scale_scripts("q1"))

    run_scale(out, clients)

    summary_call = clients["consolidation"].calls[2]  # depois das duas consolidações
    assert summary_call["system"] == SUMMARY_PROMPT
    assert summary_call["max_tokens"] == SUMMARY_MAX
    assert summary_call["schema"]["required"] == ["summary"]
    assert total_calls(clients) == CALLS + 3  # o resumo e as duas respostas novas
    result = read_result(out)
    assert list(result["conditions"]) == [*CONDITIONS, *SCALE]
    assert [result["conditions"][c]["label"] for c in SCALE] == ["wrong", "abstained"]


def test_the_summary_is_costed_with_the_consolidation_model_and_apart_from_the_answers(out):
    clients = clients_for(scale_scripts("q1"))
    models = {**MODELS, "consolidation": "claude-haiku-5-5"}  # outro preço que o do `answer`

    run_eval(
        make_dataset(make_question()),
        out=out,
        clients=clients,
        models=models,
        max_cost_usd=100.0,
        conditions=SIX_CONDITIONS,
        compact_at=WINDOW,
        now=NOW,
    )

    result = read_result(out)
    expected = cost_usd("claude-haiku-5-5", *FAKE_USAGE)
    assert result["compaction"] == {
        "summaries": 1,
        "calls": 1,
        "input_tokens": 100,
        "output_tokens": 10,
        "cost_usd": expected,
    }
    assert expected != cost_usd(MODELS["answer"], *FAKE_USAGE)
    answers = result["conditions"][COMPACTED]
    assert answers["calls"] == 1  # a resposta; o resumo não conta nela
    assert answers["cost_usd"] == cost_usd(MODELS["answer"], *FAKE_USAGE)
    assert result["stages"]["answer"]["calls"] == CALLS_BY_STAGE[2] + 2
    stages_cost = sum(stage["cost_usd"] for stage in result["stages"].values())
    assert result["cost_usd"] == pytest.approx(stages_cost + expected)


def test_compacted_answers_with_the_last_summary_and_the_sessions_after_it(out):
    clients = clients_for(scale_scripts("q1"))

    run_scale(out, clients)

    compacted_call = clients["answer"].calls[-2]
    content = compacted_call["messages"][0]["content"]
    assert compacted_call["system"] == SYSTEM_HISTORY
    assert content == (
        "Today is 2023/07/01 (Sat) 09:00.\n\nConversation history:\n"
        "Summary of the earlier conversation:\nSUMMARY-1\n\n"
        "Session date: 2023-06-20\nI swim 40 laps at the pool now.\n\n"
        "Question: How many laps do I swim now?"
    )
    entry = read_result(out)["conditions"][COMPACTED]
    assert (entry["summaries"], entry["sessions"], entry["answer"]) == (1, 1, "ANSWER-COMPACTED")
    assert entry["estimated_tokens"] == estimate_tokens(
        content.split("history:\n")[1].split("\n\nQuestion")[0]
    )


def test_raw_truncated_gets_only_the_most_recent_whole_sessions_in_date_order(out):
    clients = clients_for(scale_scripts("q1"))

    run_scale(out, clients)

    raw_call = clients["answer"].calls[-1]
    content = raw_call["messages"][0]["content"]
    assert raw_call["system"] == SYSTEM_HISTORY
    assert "Session date: 2023-06-20\nI swim 40 laps at the pool now." in content
    assert "2023-05-02" not in content and "20 laps" not in content  # a mais antiga ficou fora
    assert "SUMMARY" not in content
    entry = read_result(out)["conditions"][RAW_TRUNCATED]
    assert (entry["sessions"], entry["answer"], entry["status"]) == (1, "ANSWER-RAW", "answered")


def test_a_window_that_holds_every_session_leaves_both_conditions_with_all_and_no_summary(out):
    script = scale_scripts("q1")
    script["consolidation"].pop()  # sem resumo
    clients = clients_for(script)

    run(make_dataset(make_question()), out, clients, conditions=SIX_CONDITIONS, compact_at=1000)

    result = read_result(out)
    assert result["compaction"]["summaries"] == 0
    assert result["compaction"]["cost_usd"] == 0
    assert (
        result["conditions"][RAW_TRUNCATED]["sessions"],
        result["conditions"][COMPACTED]["sessions"],
    ) == (2, 2)
    raw_call = clients["answer"].calls[-1]["messages"][0]["content"]
    assert raw_call.index("2023-05-02") < raw_call.index("2023-06-20")


def test_no_summary_call_receives_the_question_the_answer_or_the_evidence(out):
    clients = clients_for(scale_scripts("q1"))

    run_scale(out, clients)

    summary_calls = clients["consolidation"].calls[2:]
    assert len(summary_calls) == 1
    for call in summary_calls:
        text = call["system"] + "".join(m["content"] for m in call["messages"])
        for marker in (
            "How many laps do I swim now?",
            "2023/07/01",
            "EXPECTED-ANSWER-MARKER",
            "EVIDENCE-OLD-MARKER",
        ):
            assert marker not in text
        assert "I swim 20 laps at the pool." in text  # só as sessões


def test_the_judge_gets_the_six_answers_and_the_summary_has_the_scale_conditions(out):
    clients = clients_for(scale_scripts("q1"))

    summary = run_scale(out, clients)

    (call,) = clients["judge"].calls
    assert "six candidate answers A, B, C, D, E and F" in call["system"]
    for answer in ("ANSWER-COMPACTED", "ANSWER-RAW", "ANSWER-FLAT"):
        assert answer in call["messages"][0]["content"]
    assert list(summary["labels"]) == [*CONDITIONS, *SCALE]
    assert summary["labels"][COMPACTED]["current"]["wrong"] == 1
    assert summary["labels"][RAW_TRUNCATED]["current"]["abstained"] == 1
    assert summary["not_run"] == dict.fromkeys(SIX_CONDITIONS, 0)
    assert summary["compact_at"] == WINDOW
    assert summary["input_tokens_per_answer"][COMPACTED] == 100


FIVE = tuple(c for c in SIX_CONDITIONS if c != AGENT_PLAIN)  # o ensaio da M9.7 (D-E9-16)


def test_without_agent_plain_the_condition_does_not_run_and_the_summary_has_no_o1(out):
    script = scale_scripts("q1")
    script["answer"] = script["answer"][3:]  # as 3 chamadas da `agent_plain`
    order = assignment("q1", FIVE)
    script["judge"] = [{**{f"label_{x}": "correct" for x in "abcde"}, "asks_for": "current"}]
    clients = clients_for(script)

    summary = run(make_dataset(make_question()), out, clients, conditions=FIVE, compact_at=WINDOW)

    result = read_result(out)
    assert list(result["conditions"]) == list(FIVE)
    assert len(clients["answer"].calls) == 3 + 1 + 2  # harness, flat_dated, compacted e raw
    assert "five candidate answers" in clients["judge"].calls[0]["system"]
    assert len(order) == 5 and AGENT_PLAIN not in summary["labels"]
    assert summary["changes"]["agent_plain_to_agent"] is None
    assert summary["objective"] is None
    table = format_summary(summary)
    assert "Objective O1: not measured" in table
    assert "Agent_plain to agent" not in table


def test_the_summary_and_the_table_show_the_compaction_cost_apart_and_in_the_total(out):
    clients = clients_for(scale_scripts("q1"))

    summary = run_scale(out, clients)
    table = format_summary(summary)

    compaction = stage_cost("consolidation", 1)
    assert summary["compaction"] == {"summaries": 1, "calls": 1, "cost_usd": compaction}
    assert summary["cost"]["compaction"] == compaction
    stages = sum(summary["cost"]["by_stage"].values())
    assert summary["cost"]["total"] == pytest.approx(stages + compaction)
    assert f"compaction {compaction:.4f}, total" in table
    assert f"Compaction: 1 summaries (window {WINDOW} estimated tokens), cost US$ " in table
    assert "compacted" in table and "raw_truncated" in table


def test_without_the_scale_conditions_nothing_is_compacted_and_the_table_has_no_compaction(out):
    clients = clients_for(scripts("q1"))

    summary = run(make_dataset(make_question()), out, clients)

    assert read_result(out)["compaction"] == {
        "summaries": 0,
        "calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "cost_usd": 0.0,
    }
    assert summary["compaction"]["summaries"] == 0
    assert "Compaction:" not in format_summary(summary)
    assert "compact_at" in summary


def test_the_ceiling_is_checked_before_each_summary_and_the_question_is_left_to_be_redone(out):
    probe = tmp_ref = out.parent / "probe"
    run_scale(probe, clients_for(scale_scripts("q1")))
    spent = spent_before_the_summary(read_result(probe))

    clients = clients_for(scale_scripts("q1"))
    with pytest.raises(CostCeilingError, match="cost ceiling reached"):
        run_scale(out, clients, max_cost_usd=spent * (1 - 1e-9))

    assert len(clients["consolidation"].calls) == 2  # nenhum resumo
    assert not (out / "q1" / RESULT_NAME).exists()
    assert tmp_ref == probe


def test_a_cost_at_the_ceiling_before_the_summary_does_not_stop_it(out):
    probe = out.parent / "probe"
    run_scale(probe, clients_for(scale_scripts("q1")))
    spent = spent_before_the_summary(read_result(probe))

    clients = clients_for(scale_scripts("q1"))
    run_scale(out, clients, max_cost_usd=spent * (1 + 1e-9))

    assert len(clients["consolidation"].calls) == 3


def test_the_ceiling_counts_what_the_earlier_questions_spent_before_a_summary(out):
    probe = out.parent / "probe"
    run_scale(probe, clients_for(scale_scripts("q1")))
    result = read_result(probe)
    spent = spent_before_the_summary(result)
    dataset = make_dataset(make_question("q1"), make_question("q2"))

    clients = clients_for(scale_scripts("q1", "q2"))
    # o teto cobre a 1.ª pergunta inteira (então ela roda), mas não a 2.ª antes do resumo
    ceiling = result["cost_usd"] + spent * 0.5
    with pytest.raises(CostCeilingError):
        run(
            dataset,
            out,
            clients,
            conditions=SIX_CONDITIONS,
            compact_at=WINDOW,
            max_cost_usd=ceiling,
        )

    assert (out / "q1" / RESULT_NAME).exists()
    assert not (out / "q2" / RESULT_NAME).exists()
    assert len(clients["consolidation"].calls) == 5  # 2 + resumo + 2 da pergunta 2, sem o resumo


def test_a_session_above_the_window_is_an_eval_error_with_the_question_id(out):
    clients = clients_for(scale_scripts("q1"))

    with pytest.raises(EvalError, match="question q1: a session of .* does not fit"):
        run(make_dataset(make_question()), out, clients, conditions=SIX_CONDITIONS, compact_at=10)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"conditions": (*CONDITIONS, "succession")}, "--conditions must be distinct"),
        ({"conditions": (*CONDITIONS, COMPACTED, COMPACTED)}, "--conditions must be distinct"),
        ({"conditions": (AGENT_PLAIN, FLAT_DATED)}, "must include agent and agent_checked"),
        ({"conditions": SIX_CONDITIONS, "compact_at": 0}, "window must be at least 1"),
    ],
)
def test_bad_scale_arguments_are_refused_before_anything_is_created(out, kwargs, message):
    clients = clients_for(scale_scripts("q1"))

    with pytest.raises(EvalError, match=message):
        run(make_dataset(make_question()), out, clients, **kwargs)

    assert total_calls(clients) == 0
    assert not out.exists()


def test_resuming_with_fewer_conditions_is_an_error_that_keeps_the_folder(out):
    run_scale(out, clients_for(scale_scripts("q1")))
    before = read_result(out)
    clients = clients_for(scripts("q1"))

    with pytest.raises(EvalError, match="other conditions"):
        run(make_dataset(make_question()), out, clients)

    assert total_calls(clients) == 0
    assert read_result(out) == before


def test_resuming_with_other_scale_conditions_is_an_error_that_keeps_the_folder(out):
    run(make_dataset(make_question()), out, clients_for(scripts("q1")))
    before = read_result(out)
    clients = clients_for(scale_scripts("q1"))

    with pytest.raises(EvalError, match="other conditions"):
        run_scale(out, clients)

    assert total_calls(clients) == 0
    assert read_result(out) == before
    assert set(SCALE_CONDITIONS) == set(SCALE)


# --- sessão sem `memory` (achado 23 da E11; igual ao hook da E10, D-E10-14) ------------------


def three_session_question() -> Question:
    middle = SessionEvent("Nothing worth keeping here.", "2023-06-01T10:00:00", "longmemeval:mid")
    old, new = make_question().events
    return replace(make_question(), events=(old, middle, new))


def test_a_session_with_no_memory_does_not_drop_the_question(out):
    script = scripts("q1")
    script["extraction"] = [extraction_reply(OLD), extraction_reply(), extraction_reply(NEW)]
    clients = clients_for(script)

    summary = run(make_dataset(three_session_question()), out, clients)

    result = read_result(out)
    assert result["no_memory_events"] == [
        {
            "session_id": "mid",
            "discarded": 0,
            "discard_reasons": [],
            "calls": 1,
            "input_tokens": 100,
            "output_tokens": 10,
            "cost_usd": pytest.approx(stage_cost("extraction", 1)),
        }
    ]
    assert result["session_ids"] == ["old", "mid", "new"]
    assert result["event_ids"] == [1, 2]  # a sessão sem `memory` não grava `event`
    assert [item["event_id"] for item in result["per_event"]] == [1, 2]
    assert len(result["memory_ids"]) == 2
    assert result["stages"]["extraction"]["calls"] == 3  # o uso da extração é contado
    assert result["stages"]["extraction"]["cost_usd"] == pytest.approx(stage_cost("extraction", 3))
    assert [len(clients[stage].calls) for stage in STAGES] == [3, 2, 7, 1]  # sem consolidar
    assert summary["no_memory_events"] == 1
    # o custo das 3 extrações se divide por 3 sessões (2 com `memory` e 1 sem)
    assert summary["cost"]["extraction_per_event"] == pytest.approx(stage_cost("extraction", 1))
    assert "1 sessions with no memory extracted" in format_summary(summary)


def test_a_session_whose_memories_were_all_discarded_is_recorded_with_the_reasons(out):
    bad = {"title": "T", "description": "T", "excerpts": ["not in the text"]}
    script = scripts("q1")
    script["extraction"] = [extraction_reply(OLD), {"memories": [bad]}] + [{"memories": [bad]}] * 2
    script["extraction"] += [extraction_reply(NEW)]
    clients = clients_for(script)

    run(make_dataset(three_session_question()), out, clients)

    (entry,) = read_result(out)["no_memory_events"]
    assert entry["session_id"] == "mid"
    assert entry["discarded"] == 1
    assert entry["discard_reasons"] == ["excerpts not literal"]
    assert entry["calls"] == 3


def test_a_result_json_without_no_memory_events_is_still_resumed(out):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for(scripts("q1")))
    path = out / "q1" / RESULT_NAME
    data = json.loads(path.read_text(encoding="utf-8"))
    del data["no_memory_events"]
    path.write_text(json.dumps(data), encoding="utf-8")
    silent = clients_for({stage: [] for stage in STAGES})

    again = run(dataset, out, silent)

    assert total_calls(silent) == 0
    assert again["no_memory_events"] == 0
    assert again["cost"]["extraction_per_event"] == pytest.approx(stage_cost("extraction", 1))


# --- espera do `retry-after` (achado 24 da E11) ------------------------------------------------


def rate_limited(retry_after):
    return LLMRateLimitError("Anthropic API rate limit reached; try again later", retry_after)


def test_the_eval_waits_for_the_retry_after_and_repeats_the_call(out):
    script = scripts("q1")
    script["extraction"].insert(0, rate_limited(3))
    clients = clients_for(script)
    waits, messages = [], []

    summary = run(
        make_dataset(make_question()), out, clients, sleep=waits.append, progress=messages.append
    )

    assert waits == [3]
    assert any("rate limit: waiting 3 s" in message for message in messages)
    assert summary["questions"]["total"] == 1
    assert len(clients["extraction"].calls) == 3  # a chamada repetida é a mesma
    assert clients["extraction"].calls[0] == clients["extraction"].calls[1]


def test_the_wait_also_covers_the_calls_with_tools(out):
    script = scripts("q1")
    script["answer"].insert(0, rate_limited(2))
    waits = []

    run(make_dataset(make_question()), out, clients_for(script), sleep=waits.append)

    assert waits == [2]


@pytest.mark.parametrize("retry_after", [None, RATE_LIMIT_MAX_WAIT + 1])
def test_a_rate_limit_without_a_usable_retry_after_is_an_eval_error(out, retry_after):
    script = scripts("q1")
    script["extraction"].insert(0, rate_limited(retry_after))
    waits = []

    with pytest.raises(EvalError, match="question q1: Anthropic API rate limit reached"):
        run(make_dataset(make_question()), out, clients_for(script), sleep=waits.append)

    assert waits == []


def test_after_five_waits_the_sixth_rate_limit_is_an_eval_error(out):
    script = scripts("q1")
    script["extraction"][:0] = [rate_limited(1)] * (RATE_LIMIT_RETRIES + 1)
    clients = clients_for(script)
    waits = []

    with pytest.raises(EvalError, match="rate limit reached"):
        run(make_dataset(make_question()), out, clients, sleep=waits.append)

    assert waits == [1] * RATE_LIMIT_RETRIES
    assert len(clients["extraction"].calls) == RATE_LIMIT_RETRIES + 1


def test_the_wait_happens_below_the_consolidation_so_its_llm_error_is_never_reached(out):
    script = scripts("q1")
    script["consolidation"].insert(0, rate_limited(4))
    waits = []

    run(make_dataset(make_question()), out, clients_for(script), sleep=waits.append)

    assert waits == [4]
