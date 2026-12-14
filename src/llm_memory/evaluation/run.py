"""Execução e relatório da E5a (PRD E5a, §5.7, D-E5a-9): uma pergunta por vez, sem paralelismo.

Por pergunta, em `<out>/<question_id>/`: um `memory.db` novo, os `event`s ingeridos em ordem (com a
consolidação da E3 depois de cada um), as respostas das duas condições e o julgamento, tudo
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
from llm_memory.evaluation.answer import CONDITIONS, answer_question, build_context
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
        "diagnostic",
        "stages",
        "cost_usd",
    }
)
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
    questions = list(dataset.questions)
    if question_ids:
        known = {question.question_id for question in questions}
        unknown = [question_id for question_id in question_ids if question_id not in known]
        if unknown:
            raise EvalError(f"unknown question ids: {', '.join(unknown)}")
        questions = [q for q in questions if q.question_id in set(question_ids)]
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
            # `flat`: toda `memory` extraída, uma vez: os `head`s e as que saíram da `surface`.
            not_heads = [m for ids in memory_ids for m in ids if m not in heads]
            answers: dict[str, str] = {}
            for condition in CONDITIONS:
                context = build_context(store, condition, not_heads)
                answer = answer_question(clients["answer"], question, context)
                _count(stages["answer"], 1, answer.input_tokens, answer.output_tokens)
                answers[condition] = answer.text
            verdict = judge_question(
                clients["judge"], question, answers, [title for _, title in store.heads_list()]
            )
            _count(stages["judge"], 1, verdict.input_tokens, verdict.output_tokens)
    except (LLMError, IngestionError, StorageError) as error:
        raise EvalError(f"question {question.question_id}: {error}") from error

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
        "conditions": {
            condition: {"answer": answers[condition], "label": verdict.labels[condition]}
            for condition in CONDITIONS
        },
        "diagnostic": {
            "surface_has_obsolete": verdict.surface_has_obsolete,
            "surface_has_current": verdict.surface_has_current,
        },
        "stages": stages,
        "cost_usd": sum(usage["cost_usd"] for usage in stages.values()),
    }
    _write_json(folder / RESULT_NAME, result)
    return result


def _summarize(results: list[dict], sha256: str, models: Mapping[str, str], date: str) -> dict:
    groups = {"answerable": False, "abstention": True}
    labels = {
        condition: {
            group: {
                label: sum(
                    1
                    for result in results
                    if result["is_abstention"] is is_abstention
                    and result["conditions"][condition]["label"] == label
                )
                for label in LABELS
            }
            for group, is_abstention in groups.items()
        }
        for condition in CONDITIONS
    }
    by_stage = {
        stage: sum(result["stages"][stage]["cost_usd"] for result in results) for stage in STAGES
    }
    events = sum(len(result["event_ids"]) for result in results)
    consolidations = sum(result["stages"]["consolidation"]["calls"] for result in results)
    return {
        "dataset_sha256": sha256,
        "date": date,
        "models": dict(models),
        "questions": {
            "total": len(results),
            "answerable": sum(not result["is_abstention"] for result in results),
            "abstention": sum(result["is_abstention"] for result in results),
        },
        "labels": labels,
        "outcomes": {
            outcome: sum(result["outcomes"][outcome] for result in results) for outcome in OUTCOMES
        },
        "refusals": sum(len(result["refusals"]) for result in results),
        "diagnostic": {
            key: sum(result["diagnostic"][key] for result in results)
            for key in ("surface_has_obsolete", "surface_has_current")
        },
        "cost": {
            "total": sum(by_stage.values()),
            "by_stage": by_stage,
            "extraction_per_event": by_stage["extraction"] / events if events else None,
            "consolidation_per_call": by_stage["consolidation"] / consolidations
            if consolidations
            else None,
        },
    }


def format_summary(summary: dict) -> str:
    """Tabela de texto do resumo, para a `stdout` do `eval` (§5.7)."""
    questions = summary["questions"]
    lines = [
        f"Dataset SHA-256: {summary['dataset_sha256']}",
        f"Date: {summary['date']}",
        "Models: " + ", ".join(f"{stage}={model}" for stage, model in summary["models"].items()),
        f"Questions: {questions['total']} "
        f"({questions['answerable']} answerable, {questions['abstention']} abstention)",
    ]
    for group in ("answerable", "abstention"):
        lines += ["", f"Labels, {group} questions", f"{'condition':<12}" + _row(LABELS)]
        lines += [
            f"{condition:<12}" + _row([counts[group][label] for label in LABELS])
            for condition, counts in summary["labels"].items()
        ]
    diagnostic = summary["diagnostic"]
    cost = summary["cost"]
    lines += [
        "",
        "Outcomes: "
        + ", ".join(f"{outcome} {count}" for outcome, count in summary["outcomes"].items())
        + f" (refusals: {summary['refusals']})",
        f"Surface diagnostic: obsolete value in {diagnostic['surface_has_obsolete']} "
        f"and current value in {diagnostic['surface_has_current']} "
        f"of {questions['total']} questions",
        "Cost (US$): "
        + ", ".join(f"{stage} {value:.4f}" for stage, value in cost["by_stage"].items())
        + f", total {cost['total']:.4f}",
        f"Cost per event (extraction): {_money(cost['extraction_per_event'])}; "
        f"per consolidation call: {_money(cost['consolidation_per_call'])}",
    ]
    return "\n".join(lines)


def _row(values: Sequence[object]) -> str:
    return "".join(f"{value!s:>11}" for value in values)


def _money(value: float | None) -> str:
    return "n/a" if value is None else f"US$ {value:.4f}"
