"""Execução e relatório da E5a/E5b (PRD E5b, §5.7; PRD E5a, D-E5a-9): uma pergunta por vez, sem
paralelismo.

Por pergunta, em `<out>/<question_id>/`: um `memory.db` novo, os `event`s ingeridos em ordem (com a
consolidação da E3 depois de cada um), as respostas das três condições e o julgamento, tudo
gravado em `result.json` por último e de uma vez. Pergunta com `result.json` completo é pulada;
sem ele, a pasta é apagada e a pergunta é refeita do zero. O teto de custo é conferido antes de cada
pergunta, pelos *tokens* devolvidos pela API (`pricing.py`). Nenhuma mensagem traz conteúdo de
`event`, `title`, `excerpt` ou resposta: só `id`s, contagens e valores.
"""

import json
import math
import os
import re
import shutil
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from llm_memory.consolidation.decide import OUTCOMES
from llm_memory.consolidation.run import consolidate_event
from llm_memory.evaluation.agent import answer_with_agent
from llm_memory.evaluation.answer import (
    AGENT,
    CONDITIONS,
    FLAT_DATED,
    SUCCESSION,
    SYSTEM,
    SYSTEM_FLAT_DATED,
    answer_question,
    build_context,
)
from llm_memory.evaluation.dataset import Dataset, Question
from llm_memory.evaluation.judge import LABELS, judge_question
from llm_memory.evaluation.pricing import cost_usd
from llm_memory.ingestion.errors import IngestionError
from llm_memory.ingestion.ingest import ingest
from llm_memory.llm import LLMClient, LLMError
from llm_memory.storage import Layout, StorageError, Store

STAGES = ("extraction", "consolidation", "answer", "judge")
DEFAULT_ANSWER_MODEL = "claude-sonnet-5-5"  # D-E5a-6
DEFAULT_JUDGE_MODEL = "claude-haiku-5-5"  # D-E5a-6
RESULT_NAME = "result.json"
SUMMARY_NAME = "summary.json"
RESULT_KEYS = frozenset(
    {
        "question_id",
        "is_abstention",
        "event_ids",
        "memory_ids",
        "decisions",
        "outcomes",
        "refusals",
        "conditions",
        "asks_for",
        "stages",
        "cost_usd",
    }
)
GROUPS = ("current", "previous", "abstention")
# D-E5b-5, meta do O1: o `agent` com `other_version` em no máximo 1 das perguntas de valor atual.
MAX_AGENT_OTHER_VERSION_CURRENT = 1
_SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")  # o `question_id` vira nome de pasta


class EvalError(Exception):
    """Argumento ou execução inválida; a mensagem traz só `id`s, contagens e valores."""


class CostCeilingError(EvalError):
    """O custo acumulado passou de `--max-cost-usd` antes de começar uma pergunta."""

    def __init__(self, spent: float, ceiling: float):
        super().__init__(
            f"cost ceiling reached: spent US$ {spent:.4f}, above the limit of US$ {ceiling:.4f}; "
            "run again with a higher --max-cost-usd to resume"
        )
        self.spent = spent
        self.ceiling = ceiling


def run_eval(
    dataset: Dataset,
    *,
    out: Path,
    max_cost_usd: float,
    clients: Mapping[str, LLMClient],
    models: Mapping[str, str],
    question_ids: Sequence[str] = (),
    limit: int | None = None,
    progress: Callable[[str], None] = lambda message: None,
    now: datetime | None = None,
) -> dict:
    """Roda (ou retoma) as perguntas e devolve o resumo, também gravado em `<out>/summary.json`.

    `clients` e `models` têm uma entrada por estágio (`STAGES`). `EvalError` para argumento
    inválido; `CostCeilingError` se o teto passou; `LLMError`, `IngestionError` e `StorageError`
    de uma pergunta sobem como `EvalError` com o `id` dela.
    """
    if not 0 < max_cost_usd < math.inf:
        raise EvalError("--max-cost-usd must be a positive number")
    for model in models.values():
        cost_usd(model, 0, 0)  # `PricingError` se o modelo não tem preço
    questions = _select(dataset, question_ids, limit)
    out.mkdir(parents=True, exist_ok=True)

    results: dict[str, dict] = {}
    for question in questions:
        existing = _read_complete(out / question.question_id / RESULT_NAME, question.question_id)
        if existing is not None:
            results[question.question_id] = existing
    spent = sum(result["cost_usd"] for result in results.values())
    for question in questions:
        if question.question_id in results:
            progress(f"question {question.question_id}: already complete, skipped")
            continue
        if spent > max_cost_usd:
            raise CostCeilingError(spent, max_cost_usd)
        result = _run_question(question, out / question.question_id, clients, models)
        results[question.question_id] = result
        spent += result["cost_usd"]
        progress(f"question {question.question_id}: done, cost US$ {result['cost_usd']:.4f}")

    summary = _summarize(
        [results[question.question_id] for question in questions],
        dataset.sha256,
        models,
        (now or datetime.now(UTC)).isoformat(timespec="seconds"),
    )
    _write_json(out / SUMMARY_NAME, summary)
    return summary


def _select(dataset: Dataset, question_ids: Sequence[str], limit: int | None) -> list[Question]:
    """Sem `question_ids`, a seleção da D-E5a-3 (`dataset.default_ids`); com eles, qualquer uma
    das perguntas carregadas, na ordem do arquivo. O `--limit` vale depois."""
    by_id = {question.question_id: question for question in dataset.questions}
    if question_ids:
        unknown = [question_id for question_id in question_ids if question_id not in by_id]
        if unknown:
            raise EvalError(f"unknown question ids: {', '.join(unknown)}")
        questions = [q for q in dataset.questions if q.question_id in set(question_ids)]
    else:
        questions = [by_id[question_id] for question_id in dataset.default_ids]
    if limit is not None:
        if limit < 1:
            raise EvalError("--limit must be at least 1")
        questions = questions[:limit]
    for question in questions:
        if not _SAFE_NAME.fullmatch(question.question_id):
            raise EvalError(f"question id {question.question_id!r} is not usable as a folder name")
    return questions


def _read_complete(path: Path, question_id: str) -> dict | None:
    """O `result.json` se está inteiro e é da pergunta; `None` se falta ou é inválido."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):  # ausente, ilegível, truncado ou fora de UTF-8: a refazer
        return None
    if not isinstance(data, dict) or not data.keys() >= RESULT_KEYS:
        return None
    if data["question_id"] != question_id or not isinstance(data["cost_usd"], int | float):
        return None
    return data


def _write_json(path: Path, data: dict) -> None:
    """Grava por inteiro ou nada: escreve num temporário e troca (o arquivo só existe pronto)."""
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8", "\n")
    os.replace(temporary, path)


def _count(stage: dict, calls: int, input_tokens: int, output_tokens: int) -> None:
    stage["calls"] += calls
    stage["input_tokens"] += input_tokens
    stage["output_tokens"] += output_tokens


def _usage(calls: int, input_tokens: int, output_tokens: int, model: str) -> dict:
    return {
        "calls": calls,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": cost_usd(model, input_tokens, output_tokens),
    }


def _run_question(
    question: Question, folder: Path, clients: Mapping[str, LLMClient], models: Mapping[str, str]
) -> dict:
    if folder.exists():
        shutil.rmtree(folder)
    stages = {
        stage: {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
        for stage in STAGES
    }
    event_ids: list[int] = []
    memory_ids: list[list[int]] = []
    outcomes = dict.fromkeys(OUTCOMES, 0)
    refusals: list[list] = []
    try:
        with Store.open(Layout(folder)) as store:
            for event in question.events:
                ingested = ingest(
                    store,
                    clients["extraction"],
                    event.text,
                    source=event.source,
                    occurred_at=event.occurred_at,
                )
                _count(
                    stages["extraction"],
                    ingested.calls,
                    ingested.input_tokens,
                    ingested.output_tokens,
                )
                consolidated = consolidate_event(
                    store,
                    clients["consolidation"],
                    ingested.event_id,
                    linked_by="ingestion",
                    model=models["consolidation"],
                )
                _count(
                    stages["consolidation"],
                    consolidated.calls,
                    consolidated.input_tokens,
                    consolidated.output_tokens,
                )
                if consolidated.llm_error is not None:
                    raise LLMError(consolidated.llm_error)
                event_ids.append(ingested.event_id)
                memory_ids.append(list(ingested.memory_ids))
                for outcome, count in consolidated.outcomes.items():
                    outcomes[outcome] += count
                refusals.extend([r.memory_id, r.rule] for r in consolidated.refusals)

            decisions = []
            for memory_id in (m for ids in memory_ids for m in ids):
                decision = store.get_decision(memory_id)  # sem linha: recusada, ainda `pending`
                if decision is not None:
                    decisions.append([memory_id, decision.outcome, decision.target_id])
            heads = {head_id for head_id, _ in store.heads_list()}
            # `flat_dated`: toda `memory` extraída, uma vez (`head`s e as que saíram da `surface`).
            not_heads = [m for ids in memory_ids for m in ids if m not in heads]
            answer_model = models["answer"]
            conditions: dict[str, dict] = {}
            for condition in CONDITIONS:
                if condition == AGENT:
                    agent = answer_with_agent(clients["answer"], store, question)
                    conditions[condition] = {
                        "answer": agent.text,
                        **_usage(
                            agent.turns, agent.input_tokens, agent.output_tokens, answer_model
                        ),
                        "turns": agent.turns,
                        "tool_calls": [list(call) for call in agent.tool_calls],
                        "turn_limit": agent.turn_limit,
                    }
                    continue
                system = SYSTEM if condition == SUCCESSION else SYSTEM_FLAT_DATED
                context = build_context(store, condition, not_heads)
                answer = answer_question(clients["answer"], question, context, system)
                conditions[condition] = {
                    "answer": answer.text,
                    **_usage(1, answer.input_tokens, answer.output_tokens, answer_model),
                }
            verdict = judge_question(
                clients["judge"], question, {c: conditions[c]["answer"] for c in CONDITIONS}
            )
            _count(stages["judge"], 1, verdict.input_tokens, verdict.output_tokens)
    except (LLMError, IngestionError, StorageError) as error:
        raise EvalError(f"question {question.question_id}: {error}") from error

    for condition in CONDITIONS:
        conditions[condition]["label"] = verdict.labels[condition]
        _count(
            stages["answer"],
            conditions[condition]["calls"],
            conditions[condition]["input_tokens"],
            conditions[condition]["output_tokens"],
        )
    for stage, usage in stages.items():
        usage["cost_usd"] = cost_usd(models[stage], usage["input_tokens"], usage["output_tokens"])
    result = {
        "question_id": question.question_id,
        "is_abstention": question.abstention,
        "event_ids": event_ids,
        "memory_ids": memory_ids,
        "decisions": decisions,
        "outcomes": outcomes,
        "refusals": refusals,
        "conditions": conditions,
        "asks_for": verdict.asks_for,
        "stages": stages,
        "cost_usd": sum(usage["cost_usd"] for usage in stages.values()),
    }
    _write_json(folder / RESULT_NAME, result)
    return result


def _group(result: dict) -> str:
    return "abstention" if result["is_abstention"] else result["asks_for"]


def _mean(total: float, count: int) -> float | None:
    return total / count if count else None


def _summarize(results: list[dict], sha256: str, models: Mapping[str, str], date: str) -> dict:
    labels = {
        condition: {
            group: {
                label: sum(
                    1
                    for result in results
                    if _group(result) == group and result["conditions"][condition]["label"] == label
                )
                for label in LABELS
            }
            for group in GROUPS
        }
        for condition in CONDITIONS
    }
    by_stage = {
        stage: sum(result["stages"][stage]["cost_usd"] for result in results) for stage in STAGES
    }
    events = sum(len(result["event_ids"]) for result in results)
    consolidations = sum(result["stages"]["consolidation"]["calls"] for result in results)
    calls_by_stage = {
        stage: sum(result["stages"][stage]["calls"] for result in results) for stage in STAGES
    }
    total = sum(by_stage.values())
    agent_other_version = labels[AGENT]["current"]["other_version"]
    agent_correct = sum(labels[AGENT][group]["correct"] for group in ("current", "previous"))
    flat_dated_correct = sum(
        labels[FLAT_DATED][group]["correct"] for group in ("current", "previous")
    )
    return {
        "dataset_sha256": sha256,
        "date": date,
        "models": dict(models),
        "questions": {
            "total": len(results),
            "answerable": sum(not result["is_abstention"] for result in results),
            "abstention": sum(result["is_abstention"] for result in results),
            "current": sum(_group(result) == "current" for result in results),
            "previous": sum(_group(result) == "previous" for result in results),
        },
        "labels": labels,
        "turn_limit": sum(result["conditions"][AGENT]["turn_limit"] for result in results),
        "input_tokens_per_answer": {
            condition: _mean(
                sum(result["conditions"][condition]["input_tokens"] for result in results),
                len(results),
            )
            for condition in CONDITIONS
        },
        "outcomes": {
            outcome: sum(result["outcomes"][outcome] for result in results) for outcome in OUTCOMES
        },
        "refusals": sum(len(result["refusals"]) for result in results),
        "calls": {"total": sum(calls_by_stage.values()), "by_stage": calls_by_stage},
        "cost": {
            "total": total,
            "by_stage": by_stage,
            "extraction_per_event": _mean(by_stage["extraction"], events),
            "consolidation_per_call": _mean(by_stage["consolidation"], consolidations),
            "per_question": _mean(total, len(results)),
            "per_answer": {
                condition: _mean(
                    sum(result["conditions"][condition]["cost_usd"] for result in results),
                    len(results),
                )
                for condition in CONDITIONS
            },
        },
        "objective": {
            "agent_other_version_current": agent_other_version,
            "max_other_version_current": MAX_AGENT_OTHER_VERSION_CURRENT,
            "agent_correct": agent_correct,
            "flat_dated_correct": flat_dated_correct,
            "met": agent_other_version <= MAX_AGENT_OTHER_VERSION_CURRENT
            and agent_correct >= flat_dated_correct,
        },
    }


def format_summary(summary: dict) -> str:
    """Tabela de texto do resumo, para a `stdout` do `eval` (§5.7)."""
    questions = summary["questions"]
    lines = [
        f"Dataset SHA-256: {summary['dataset_sha256']}",
        f"Date: {summary['date']}",
        "Models: " + ", ".join(f"{stage}={model}" for stage, model in summary["models"].items()),
        f"Questions: {questions['total']} ({questions['current']} current value, "
        f"{questions['previous']} previous value, {questions['abstention']} abstention)",
    ]
    for group in GROUPS:
        lines += ["", f"Labels, {group} questions", f"{'condition':<12}" + _row(LABELS)]
        lines += [
            f"{condition:<12}" + _row([counts[group][label] for label in LABELS])
            for condition, counts in summary["labels"].items()
        ]
    cost = summary["cost"]
    objective = summary["objective"]
    lines += [
        "",
        f"Agent turn limit reached: {summary['turn_limit']} of {questions['total']} questions",
        "Mean input tokens per answer: "
        + ", ".join(f"{c} {_number(v)}" for c, v in summary["input_tokens_per_answer"].items()),
        "Outcomes: "
        + ", ".join(f"{outcome} {count}" for outcome, count in summary["outcomes"].items())
        + f" (refusals: {summary['refusals']})",
        f"Calls: total {summary['calls']['total']}, "
        + ", ".join(f"{stage} {count}" for stage, count in summary["calls"]["by_stage"].items()),
        "Cost (US$): "
        + ", ".join(f"{stage} {value:.4f}" for stage, value in cost["by_stage"].items())
        + f", total {cost['total']:.4f}",
        f"Cost per event (extraction): {_money(cost['extraction_per_event'])}; "
        f"per consolidation call: {_money(cost['consolidation_per_call'])}; "
        f"per question: {_money(cost['per_question'])}",
        "Cost per answer: " + ", ".join(f"{c} {_money(v)}" for c, v in cost["per_answer"].items()),
        f"Objective O1: {'met' if objective['met'] else 'not met'} "
        f"(agent other_version on current-value questions "
        f"{objective['agent_other_version_current']}, limit "
        f"{objective['max_other_version_current']}; agent correct {objective['agent_correct']} "
        f"vs flat_dated correct {objective['flat_dated_correct']})",
    ]
    return "\n".join(lines)


def _row(values: Sequence[object]) -> str:
    return "".join(f"{value!s:>11}" for value in values)


def _money(value: float | None) -> str:
    return "n/a" if value is None else f"US$ {value:.4f}"


def _number(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0f}"
