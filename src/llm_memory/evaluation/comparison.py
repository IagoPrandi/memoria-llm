"""Resumo pareado da E11 (PRD E11, §5.5, D-E11-10, D-E11-13): acertos por condição e por tipo,
pares discordantes do `rag` com as condições de memória, intervalo de Wilson, teste exato de
McNemar, custo (por resposta, por acerto e totais com e sem a construção da memória) e latência
por etapa (mediana e p90).

O que se mede é o `result.json` de cada pergunta; nada aqui chama a API. O resultado é descritivo
(D-E11-9): nenhuma meta de acertos, custo ou latência. As *knowledge-update* são perguntas já vistas
nas etapas anteriores (D-E11-13): ficam num estrato à parte e fora do total geral e dos pares
principais.
"""

import math
import statistics
from collections.abc import Mapping, Sequence

from llm_memory.evaluation.answer import (
    AGENT,
    AGENT_CHECKED,
    AGENT_PLAIN,
    COMPACTED,
    FLAT_DATED,
    RAG,
)
from llm_memory.evaluation.dataset import KNOWLEDGE_UPDATE

ANSWERED = "answered"
CORRECT = "correct"
ABSTAINED = "abstained"
Z_95 = 1.96
# Condições que usam a memória construída por pergunta (extração e `consolidation`); só elas têm
# custo de construção. A `compacted` tem o dos resumos; `raw_truncated` e `rag` não têm.
MEMORY_CONDITIONS = (AGENT_PLAIN, AGENT, AGENT_CHECKED, FLAT_DATED)
LATENCY_STAGES = ("retrieval", "reader", "judge")
PAIRED_WITH_RAG = (AGENT_CHECKED, FLAT_DATED)
SEEN_TYPE = KNOWLEDGE_UPDATE


def wilson(successes: int, total: int) -> tuple[float, float] | None:
    """Intervalo de Wilson de 95% da proporção `successes` / `total`; `None` sem respostas."""
    if total == 0:
        return None
    p = successes / total
    z2 = Z_95**2
    denominator = 1 + z2 / total
    center = (p + z2 / (2 * total)) / denominator
    half = Z_95 * math.sqrt(p * (1 - p) / total + z2 / (4 * total**2)) / denominator
    return max(0.0, center - half), min(1.0, center + half)


def mcnemar_exact(only_first: int, only_second: int) -> float:
    """Valor-p do teste exato de McNemar (binomial bilateral com p = 0,5) sobre os `only_first` e
    `only_second` pares discordantes; sem discordantes, 1."""
    discordant = only_first + only_second
    if discordant == 0:
        return 1.0
    tail = sum(math.comb(discordant, k) for k in range(min(only_first, only_second) + 1))
    return min(1.0, 2 * tail / 2**discordant)


def percentile_90(values: Sequence[float]) -> float | None:
    """P90 pelo posto mais próximo (o `ceil(0,9 n)`-ésimo menor valor); `None` sem valores."""
    if not values:
        return None
    return sorted(values)[math.ceil(0.9 * len(values)) - 1]


def _median(values: Sequence[float]) -> float | None:
    return statistics.median(values) if values else None


def _mean(values: Sequence[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _is_correct(result: Mapping, condition: str) -> bool:
    """Acerto: rótulo `correct` ou, na pergunta de abstenção, `abstained` (a resposta certa)."""
    label = result["conditions"][condition]["label"]
    return label == CORRECT or (result["is_abstention"] and label == ABSTAINED)


def _answer_cost(entry: Mapping) -> float:
    """Custo da resposta: o do leitor e, no `rag`, os *embeddings* da recuperação. O juiz é uma
    chamada só por pergunta, de todas as condições: fica à parte (`judge`)."""
    return entry["cost_usd"] + entry.get("embeddings", {}).get("cost_usd", 0.0)


def _construction_cost(result: Mapping, condition: str) -> float:
    if condition in MEMORY_CONDITIONS:
        stages = result["stages"]
        return stages["extraction"]["cost_usd"] + stages["consolidation"]["cost_usd"]
    if condition == COMPACTED:
        return result["compaction"]["cost_usd"]
    return 0.0


def _latency(condition: str, entries: Sequence[Mapping]) -> dict | None:
    """Mediana e p90 por etapa. A recuperação só existe no `rag`; `excluded` são as respostas com
    latência `null` (vetor vindo do cache), fora da mediana e do p90."""
    timed = [entry["latency_seconds"] for entry in entries if "latency_seconds" in entry]
    if not timed:
        return None
    stages = {}
    for stage in LATENCY_STAGES:
        if stage == "retrieval" and condition != RAG:
            stages[stage] = None
            continue
        values = [latency[stage] for latency in timed if latency[stage] is not None]
        stages[stage] = {
            "median": _median(values),
            "p90": percentile_90(values),
            "n": len(values),
            "excluded": len(timed) - len(values),
        }
    return stages


def _condition(results: Sequence[Mapping], condition: str) -> dict:
    ran = [
        (result, result["conditions"][condition])
        for result in results
        if result["conditions"][condition]["status"] == ANSWERED
    ]
    entries = [entry for _, entry in ran]
    correct = sum(_is_correct(result, condition) for result, _ in ran)
    costs = [_answer_cost(entry) for entry in entries]
    built = sum(_construction_cost(result, condition) for result, _ in ran)
    totals = {"without_construction": sum(costs), "with_construction": sum(costs) + built}
    summary = {
        "answered": len(entries),
        "correct": correct,
        "wilson": wilson(correct, len(entries)),
        "tokens_read": _mean([entry["input_tokens"] for entry in entries]),
        "cost_per_answer": {"mean": _mean(costs), "median": _median(costs)},
        "construction": {
            "per_question": _mean([_construction_cost(result, condition) for result, _ in ran]),
            "total": built,
        },
        "total": totals,
        "cost_per_correct": {
            name: (total / correct if correct else None) for name, total in totals.items()
        },
        "latency": _latency(condition, entries),
    }
    if condition == RAG:
        reported = [entry["embeddings"]["api_cost_usd"] for entry in entries]
        summary["embeddings"] = {
            "cost_usd": sum(entry["embeddings"]["cost_usd"] for entry in entries),
            "api_cost_usd": None if None in reported else sum(reported),
            "prompt_tokens": sum(entry["embeddings"]["prompt_tokens"] for entry in entries),
        }
    return summary


def _pair(results: Sequence[Mapping], first: str, second: str) -> dict:
    """Pares discordantes de `first` e `second` nas perguntas em que as duas responderam."""
    both = only_first = only_second = neither = 0
    for result in results:
        a, b = result["conditions"][first], result["conditions"][second]
        if a["status"] != ANSWERED or b["status"] != ANSWERED:
            continue
        a_correct, b_correct = _is_correct(result, first), _is_correct(result, second)
        both += a_correct and b_correct
        only_first += a_correct and not b_correct
        only_second += b_correct and not a_correct
        neither += not a_correct and not b_correct
    return {
        "both": both,
        "only_first": only_first,
        "only_second": only_second,
        "neither": neither,
        "mcnemar_p": mcnemar_exact(only_first, only_second),
    }


def _stratum(results: Sequence[Mapping], conditions: Sequence[str]) -> dict:
    types = sorted({result["question_type"] for result in results})
    return {
        "questions": len(results),
        "conditions": {condition: _condition(results, condition) for condition in conditions},
        "by_type": {
            question_type: {
                condition: {
                    "answered": sum(
                        result["conditions"][condition]["status"] == ANSWERED for result in of_type
                    ),
                    "correct": sum(_is_correct(result, condition) for result in of_type),
                }
                for condition in conditions
            }
            for question_type in types
            for of_type in [[r for r in results if r["question_type"] == question_type]]
        },
        "pairs": {
            f"{RAG}_vs_{other}": _pair(results, RAG, other)
            for other in PAIRED_WITH_RAG
            if other in conditions
        },
        "judge_cost": sum(result["stages"]["judge"]["cost_usd"] for result in results),
    }


def build(results: Sequence[Mapping], conditions: Sequence[str]) -> dict:
    """Resumo pareado de uma rodada com `rag`: o estrato principal (todas as perguntas menos as
    *knowledge-update*) e o estrato visto (as *knowledge-update*, D-E11-13)."""
    seen = [result for result in results if result["question_type"] == SEEN_TYPE]
    main = [result for result in results if result["question_type"] != SEEN_TYPE]
    concurrency = sorted(
        {result["conditions"][RAG]["embeddings"]["concurrency"] for result in results}
    )
    return {
        "concurrency": concurrency,
        "seen_type": SEEN_TYPE,
        "main": _stratum(main, conditions),
        "seen": _stratum(seen, conditions),
    }


# --- texto -----------------------------------------------------------------------------------


def _money(value: float | None) -> str:
    return "n/a" if value is None else f"US$ {value:.4f}"


def _seconds(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def _tokens(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0f}"


def _interval(interval: tuple[float, float] | None) -> str:
    return "n/a" if interval is None else f"{interval[0]:.2f}-{interval[1]:.2f}"


def stratum_lines(title: str, stratum: Mapping) -> list[str]:
    """Texto de um estrato: acertos com Wilson, por tipo, pares, custo e latência."""
    lines = ["", f"{title}: {stratum['questions']} questions"]
    if not stratum["questions"]:
        return lines
    conditions = stratum["conditions"]
    lines.append("  Correct (95% Wilson interval of the proportion):")
    lines += [
        f"    {name:<14}{c['correct']}/{c['answered']}  [{_interval(c['wilson'])}]"
        for name, c in conditions.items()
    ]
    lines.append("  Correct by question type:")
    for question_type, by_condition in stratum["by_type"].items():
        lines.append(
            f"    {question_type}: "
            + ", ".join(f"{n} {c['correct']}/{c['answered']}" for n, c in by_condition.items())
        )
    for name, pair in stratum["pairs"].items():
        first, _, second = name.partition("_vs_")
        lines.append(
            f"  Discordant pairs {first} vs {second}: {first} only {pair['only_first']}, "
            f"{second} only {pair['only_second']} (both correct {pair['both']}, neither "
            f"{pair['neither']}); exact McNemar p = {pair['mcnemar_p']:.4f}"
        )
    lines.append(
        "  Cost per answer, tokens read, totals (judge apart) and cost per correct answer:"
    )
    for name, c in conditions.items():
        lines.append(
            f"    {name:<14}mean {_money(c['cost_per_answer']['mean'])}, median "
            f"{_money(c['cost_per_answer']['median'])}, read {_tokens(c['tokens_read'])} tokens; "
            f"build per question {_money(c['construction']['per_question'])}; total "
            f"{_money(c['total']['without_construction'])} without build, "
            f"{_money(c['total']['with_construction'])} with build; per correct "
            f"{_money(c['cost_per_correct']['without_construction'])} without build, "
            f"{_money(c['cost_per_correct']['with_construction'])} with build"
        )
    lines.append(
        f"  Judge cost (one call per question, shared by the conditions): "
        f"{_money(stratum['judge_cost'])}"
    )
    lines.append("  Latency in seconds, median / p90 per stage (build not included):")
    for name, c in conditions.items():
        latency = c["latency"]
        if latency is None:
            continue
        parts = []
        for stage, values in latency.items():
            if values is None:
                continue
            text = f"{stage} {_seconds(values['median'])} / {_seconds(values['p90'])}"
            if values["excluded"]:
                text += f" ({values['excluded']} left out: vectors read from the cache)"
            parts.append(text)
        lines.append(f"    {name:<14}" + "; ".join(parts))
    return lines


def comparison_lines(comparison: Mapping) -> list[str]:
    concurrency = ", ".join(str(value) for value in comparison["concurrency"])
    return [
        "",
        f"Paired comparison with rag (descriptive, no goal). Concurrent embeddings requests: "
        f"{concurrency}",
        *stratum_lines("Main stratum (without knowledge-update)", comparison["main"]),
        *stratum_lines(
            f"Questions seen in earlier stages ({comparison['seen_type']})", comparison["seen"]
        ),
    ]
