"""Execução e relatório da E5a/E5b/E6/E7/E8/E9/E11 (PRD E5b, §5.7; PRD E5a, D-E5a-9; PRD E6, M6.4;
PRD E7, §5.4; PRD E8, §5.5; PRD E9, §5.5, M9.4; PRD E11, M11.3): uma pergunta por vez; só os
pedidos de *embeddings* da condição `rag` correm em paralelo (`Embedder.concurrency`).

Por pergunta, em `<out>/<question_id>/`: um `memory.db` novo, os `event`s ingeridos em ordem (com a
consolidação da E3 depois de cada um; com `--distractors`, junto das sessões distratoras do `_s`,
em ordem de data), as respostas das quatro condições e o julgamento, tudo
gravado em `result.json` por último e de uma vez. Pergunta com `result.json` completo é pulada;
sem ele, a pasta é apagada e a pergunta é refeita do zero. O teto de custo é conferido antes de cada
pergunta, pelos *tokens* devolvidos pela API (`pricing.py`); na `rag`, o custo dos *embeddings*
entra no da pergunta. Nenhuma mensagem traz conteúdo de `event`, `title`, `excerpt` ou resposta:
só `id`s, contagens e valores.
"""

import json
import math
import os
import re
import shutil
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from llm_memory.consolidation.candidates import SEARCH_THRESHOLD
from llm_memory.consolidation.decide import OUTCOMES
from llm_memory.consolidation.run import consolidate_event
from llm_memory.evaluation import comparison as paired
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
    RAG_HEADER,
    RAW_TRUNCATED,
    SCALE_CONDITIONS,
    SYSTEM_FLAT_DATED,
    SYSTEM_RAG,
    answer_question,
    build_context,
    build_message,
    estimate_tokens,
    tokens_for_chars,
)
from llm_memory.evaluation.compaction import (
    COMPACT_AT,
    CompactionError,
    answer_from_history,
    compact,
    history_context,
    truncate,
)
from llm_memory.evaluation.comparison import ANSWERED, CORRECT
from llm_memory.evaluation.dataset import (
    SOURCE_PREFIX,
    Dataset,
    Question,
    SessionEvent,
    load_distractors,
)
from llm_memory.evaluation.judge import LABELS, judge_question
from llm_memory.evaluation.pricing import cost_usd
from llm_memory.evaluation.rate_limit import WaitingClient
from llm_memory.harness import HarnessAnswer, Phase
from llm_memory.harness import answer as answer_with_harness
from llm_memory.ingestion.errors import IngestionError, NoValidMemoryError
from llm_memory.ingestion.ingest import ingest
from llm_memory.llm import LLMClient, LLMError
from llm_memory.storage import Layout, StorageError, Store

# Custo por resposta no resumo (`cost.per_answer`): `agent_plain` é uma chamada ao *harness* só
# sua (`list_heads` sem `triggers`), com o custo na própria linha. `agent` e `agent_checked` vêm
# da mesma chamada ao *harness* (com `triggers`). O custo e os *tokens* da chamada inteira
# (leitura e conferência) estão em `agent_checked`, e só ele entra em `stages["answer"]`, no
# custo da pergunta e no teto. O `agent` registra o uso da fase de leitura apenas para mostrar
# quanto da chamada foi a leitura: somar os dois custos por resposta conta a leitura duas vezes.
STAGES = ("extraction", "consolidation", "answer", "judge")
DEFAULT_JUDGE_MODEL = "claude-sonnet-5-5"  # D-E6-7 (na E5a/E5b era o Haiku, D-E5a-6)
RESULT_NAME = "result.json"
SUMMARY_NAME = "summary.json"
RESULT_KEYS = frozenset(
    {
        "question_id",
        "is_abstention",
        "distractors",
        "event_ids",
        "heads",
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
# M8.9 (D-E8-15): `trigger`s gravados com `paraphrase = 1` e `memory` descartadas na extração.
# Um `result.json` sem eles é de antes da M8.9: não se mistura nem se migra.
PARAPHRASE_KEYS = ("paraphrase_triggers", "discarded_memories")
# M9.4 (§5.5): sessões que entraram, contexto bruto e a opção das sessões. Um `result.json` sem
# eles é do formato anterior à E9: não se mistura nem se migra.
# M9.5 (§5.6, §5.7): `compaction` é o custo dos resumos da `compacted`, à parte das respostas.
# M9.7 (fix, D-E9-7): `per_event` é, por `event`, o número de `head`s antes de consolidar e o uso e
# o custo da extração e da consolidação; sem ele não há como medir a meta (a) nem o custo por
# faixa de `head`s, e um `result.json` sem ele não se mistura nem se migra.
# `no_memory_events` (achado 23 da E11; igual ao hook da E10, D-E10-14) não entra aqui de propósito:
# ver `_read_complete`.
SCALE_KEYS = (
    "session_ids",
    "raw_context",
    "full_sessions",
    "sample_sessions",
    "compaction",
    "per_event",
)
# D-E9-7, meta (a): o custo da `consolidation` por `event` nos últimos `GROWTH_WINDOW` `event`s da
# amostra é até `GROWTH_LIMIT` vezes o dos `GROWTH_WINDOW` primeiros depois que a busca entra
# (`heads_before` acima de `SEARCH_THRESHOLD`, D-E9-2).
GROWTH_LIMIT = 1.5
GROWTH_WINDOW = 50
# Faixas de `heads_before` do custo por `event` (M9.7.3): os limites superiores; a última é aberta.
BAND_LIMITS = (SEARCH_THRESHOLD, 300, 600, 900)
NOT_RUN = "not_run"  # `flat_dated` acima de `FLAT_LIMIT`: sem chamada e sem ir ao juiz
GROUPS = ("current", "previous", "abstention")
# D-E11-14: o texto embutido para a pergunta leva a instrução; os chunks vão sem prefixo.
QUERY_INSTRUCTION = (
    "Instruct: Given a question about a user's past conversations with an assistant, retrieve "
    "the conversation passages that answer it\nQuery: "
)
_SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")  # o `question_id` vira nome de pasta


class EmbedderLike(Protocol):
    """O que o `eval` pede ao cliente de *embeddings* (`embeddings.Embedder`); o módulo só é
    importado quando a `rag` roda, porque exige o extra `rag`."""

    model: str
    concurrency: int

    def embed(self, texts: Sequence[str]) -> Any: ...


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
    haystack: Path | None = None,
    distractors: int = 0,
    flat_limit: int = FLAT_LIMIT,
    conditions: Sequence[str] = CONDITIONS,
    compact_at: int = COMPACT_AT,
    embedder: EmbedderLike | None = None,
    clock: Callable[[], float] = time.perf_counter,
    sleep: Callable[[float], None] = time.sleep,
    progress: Callable[[str], None] = lambda message: None,
    now: datetime | None = None,
) -> dict:
    """Roda (ou retoma) as perguntas e devolve o resumo, também gravado em `<out>/summary.json`.

    `clients` e `models` têm uma entrada por estágio (`STAGES`). `EvalError` para argumento
    inválido; `CostCeilingError` se o teto passou; `LLMError`, `IngestionError` e `StorageError`
    de uma pergunta sobem como `EvalError` com o `id` dela. `haystack` (o `_s`) e `distractors`
    (N sessões distratoras por pergunta, M6.4): N > 0 exige `haystack` e `haystack` exige N > 0;
    os erros de configuração e de entrada saem antes de qualquer chamada à API. As sessões
    inteiras e a amostra (M9.4) são do `dataset` (`full_sessions`, `sample_sessions`), que já traz
    os `event`s prontos; não se combinam com `distractors`. `flat_limit` é o `FLAT_LIMIT`, em
    *tokens* estimados, acima do qual `flat_dated` fica `not_run`. `conditions` (M9.6, D-E9-16) são
    as condições que rodam (padrão, as quatro da E8): distintas, entre `ALL_CONDITIONS` e com
    `agent` e `agent_checked`, que saem da mesma chamada ao *harness*; `agent_plain` pode faltar
    (sem ela, o resumo não traz a mudança `agent_plain` para `agent` nem o objetivo O1).
    `compacted` e `raw_truncated` (M9.5) usam a janela `compact_at`; a `compacted` resume com o
    cliente e o modelo da `consolidation`, e cada resumo confere o teto de custo antes da chamada.
    A `rag` (M11.3) exige `embedder` e usa o mesmo leitor e o mesmo juiz: só o contexto muda; o
    custo dos *embeddings* entra no da pergunta e no teto. `clock` mede as latências (segundos).
    Achado 23 da E11 (igual ao hook da E10, D-E10-14): uma sessão cuja extração não deixa nenhuma
    `memory` (`NoValidMemoryError`) não derruba a pergunta; o uso da extração é contado, a sessão
    vai para `no_memory_events` e não é consolidada. Achado 24 da E11: cada cliente espera o
    `retry-after` do HTTP 429 (`sleep`, injetável; até `RATE_LIMIT_RETRIES` esperas de no máximo
    `RATE_LIMIT_MAX_WAIT` s por chamada) e repete a chamada; sem espera possível, o erro sobe.
    """
    if distractors < 0:
        raise EvalError("--distractors must be zero or a positive number")
    if distractors > 0 and haystack is None:
        raise EvalError("--distractors needs --haystack")
    if distractors == 0 and haystack is not None:
        raise EvalError("--haystack is only used with --distractors above zero")
    if distractors > 0 and (dataset.full_sessions or dataset.sample_sessions is not None):
        raise EvalError(
            "--distractors cannot be combined with --full-sessions or --sample-sessions"
        )
    unknown = [c for c in conditions if c not in ALL_CONDITIONS]
    if unknown or len(set(conditions)) != len(conditions):
        raise EvalError(
            f"--conditions must be distinct and among {', '.join(ALL_CONDITIONS)}: "
            f"got {', '.join(conditions)}"
        )
    if AGENT not in conditions or AGENT_CHECKED not in conditions:
        raise EvalError(f"--conditions must include {AGENT} and {AGENT_CHECKED}")
    selected = tuple(c for c in ALL_CONDITIONS if c in conditions)
    if RAG in selected:
        if embedder is None:
            raise EvalError(f"the {RAG} condition needs an embeddings client (OPENROUTER_API_KEY)")
        cost_usd(embedder.model, 0, 0)  # `PricingError` se o modelo não tem preço
    if compact_at < 1:
        raise EvalError("the compaction window must be at least 1 token")
    if not 0 < max_cost_usd < math.inf:
        raise EvalError("--max-cost-usd must be a positive number")
    for model in models.values():
        cost_usd(model, 0, 0)  # `PricingError` se o modelo não tem preço
    questions = _select(dataset, question_ids, limit)
    haystack_sha256 = None
    if haystack is not None:
        loaded = load_distractors(haystack, [q.question_id for q in questions], distractors)
        haystack_sha256 = loaded.sha256
        questions = [
            replace(q, events=_in_date_order(q.events, loaded.distractors[q.question_id]))
            for q in questions
        ]
    out.mkdir(parents=True, exist_ok=True)
    clients = {
        stage: WaitingClient(client, sleep=sleep, progress=progress)
        for stage, client in clients.items()
    }

    results: dict[str, dict] = {}
    for question in questions:
        existing = _read_complete(out / question.question_id / RESULT_NAME, question.question_id)
        if existing is not None:
            if existing["distractors"] != distractors:
                raise EvalError(
                    f"question {question.question_id} in --out was run with "
                    f"{existing['distractors']} distractors, not {distractors}: use another --out"
                )
            if (existing["full_sessions"], existing["sample_sessions"]) != (
                dataset.full_sessions,
                dataset.sample_sessions,
            ):
                raise EvalError(
                    f"question {question.question_id} in --out was run with another session "
                    "option (--full-sessions or --sample-sessions): use another --out"
                )
            if tuple(c for c in ALL_CONDITIONS if c in existing["conditions"]) != selected:
                raise EvalError(
                    f"question {question.question_id} in --out was run with other conditions "
                    "(--conditions): use another --out"
                )
            results[question.question_id] = existing
    spent = sum(result["cost_usd"] for result in results.values())
    for question in questions:
        if question.question_id in results:
            progress(f"question {question.question_id}: already complete, skipped")
            continue
        if spent > max_cost_usd:
            raise CostCeilingError(spent, max_cost_usd)
        result = _run_question(
            question,
            out / question.question_id,
            clients,
            models,
            distractors,
            dataset,
            flat_limit,
            selected=selected,
            compact_at=compact_at,
            spent=spent,
            max_cost_usd=max_cost_usd,
            embedder=embedder,
            clock=clock,
        )
        results[question.question_id] = result
        spent += result["cost_usd"]
        progress(f"question {question.question_id}: done, cost US$ {result['cost_usd']:.4f}")

    summary = _summarize(
        [results[question.question_id] for question in questions],
        dataset.sha256,
        models,
        (now or datetime.now(UTC)).isoformat(timespec="seconds"),
        distractors,
        haystack_sha256,
        dataset,
        flat_limit,
        selected,
        compact_at,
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


def _in_date_order(
    events: tuple[SessionEvent, ...], distractors: tuple[SessionEvent, ...]
) -> tuple[SessionEvent, ...]:
    """Junta as sessões do *oracle* e as distratoras por `occurred_at`; `sorted` é estável, então
    em empate o *oracle* vem antes e a ordem original se mantém."""
    return tuple(sorted((*events, *distractors), key=lambda event: event.occurred_at))


def _read_complete(path: Path, question_id: str) -> dict | None:
    """O `result.json` se está inteiro e é da pergunta; `None` se falta ou é inválido. `EvalError`
    é do formato da E7 (com `succession`), anterior à M8.9 (sem as marcas de
    paráfrase) ou anterior à E9 (sem `SCALE_KEYS`): o formato não se mistura nem se migra.
    A falta de `no_memory_events` não é erro: antes do achado 23 da E11 toda sessão sem `memory`
    derrubava a pergunta, então um `result.json` completo antigo tem zero sessões assim."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):  # ausente, ilegível, truncado ou fora de UTF-8: a refazer
        return None
    if not isinstance(data, dict) or not data.keys() >= RESULT_KEYS:
        return None
    if (
        data["question_id"] != question_id
        or not isinstance(data["cost_usd"], int | float)
        or not isinstance(data["conditions"], dict)
    ):
        return None
    # M11.3: o formato da E7 se reconhece pela `succession`; sem `agent_plain` (condição opcional
    # desde a E9, D-E9-16) o `result.json` é válido e a pergunta se retoma.
    if "succession" in data["conditions"]:
        raise EvalError(
            f"question {question_id} in --out has a {RESULT_NAME} in the E7 format (with "
            "succession): use another --out"
        )
    if not data.keys() >= set(PARAPHRASE_KEYS):
        raise EvalError(
            f"question {question_id} in --out has a {RESULT_NAME} from before the paraphrase "
            f"marks (without {' and '.join(PARAPHRASE_KEYS)}): use another --out"
        )
    if not data.keys() >= set(SCALE_KEYS):
        raise EvalError(
            f"question {question_id} in --out has a {RESULT_NAME} from before the scale format "
            f"(without {', '.join(SCALE_KEYS)}): use another --out"
        )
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
    question: Question,
    folder: Path,
    clients: Mapping[str, LLMClient],
    models: Mapping[str, str],
    distractors: int,
    dataset: Dataset,
    flat_limit: int,
    *,
    selected: tuple[str, ...] = CONDITIONS,
    compact_at: int = COMPACT_AT,
    spent: float = 0.0,
    max_cost_usd: float = math.inf,
    embedder: EmbedderLike | None = None,
    clock: Callable[[], float] = time.perf_counter,
) -> dict:
    if folder.exists():
        shutil.rmtree(folder)
    stages = {
        stage: {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
        for stage in STAGES
    }
    event_ids: list[int] = []
    no_memory_events: list[dict] = []
    per_event: list[dict] = []
    memory_ids: list[list[int]] = []
    outcomes = dict.fromkeys(OUTCOMES, 0)
    refusals: list[list] = []
    paraphrase_triggers = discarded_memories = 0
    compaction = {"summaries": 0, "calls": 0, "input_tokens": 0, "output_tokens": 0}
    try:
        with Store.open(Layout(folder)) as store:
            for event in question.events:
                # os `head`s da memória antes deste `event` (a `memory` nova que a extração cria
                # ainda não conta): os elegíveis da `consolidation`, que a busca limita
                heads_before = len(store.heads_list())
                try:
                    ingested = ingest(
                        store,
                        clients["extraction"],
                        event.text,
                        source=event.source,
                        occurred_at=event.occurred_at,
                    )
                except NoValidMemoryError as error:
                    # achado 23 da E11; igual ao hook da E10 (D-E10-14): nada foi gravado, o uso
                    # da extração conta, e o `event` segue sem consolidar nem entrar em
                    # `event_ids`, `memory_ids` e `per_event`
                    _count(
                        stages["extraction"], error.calls, error.input_tokens, error.output_tokens
                    )
                    no_memory_events.append(
                        {
                            "session_id": event.source.removeprefix(SOURCE_PREFIX),
                            "discarded": error.discarded,
                            "discard_reasons": list(error.reasons),
                            **_usage(
                                error.calls,
                                error.input_tokens,
                                error.output_tokens,
                                models["extraction"],
                            ),
                        }
                    )
                    continue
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
                per_event.append(
                    {
                        "event_id": ingested.event_id,
                        "heads_before": heads_before,
                        "extraction": _usage(
                            ingested.calls,
                            ingested.input_tokens,
                            ingested.output_tokens,
                            models["extraction"],
                        ),
                        "consolidation": _usage(
                            consolidated.calls,
                            consolidated.input_tokens,
                            consolidated.output_tokens,
                            models["consolidation"],
                        ),
                    }
                )
                if consolidated.llm_error is not None:
                    raise LLMError(consolidated.llm_error)
                event_ids.append(ingested.event_id)
                discarded_memories += ingested.discarded
                paraphrase_triggers += sum(
                    trigger.paraphrase
                    for memory_id in ingested.memory_ids
                    for trigger in store.triggers_of(memory_id)
                )
                memory_ids.append(list(ingested.memory_ids))
                for outcome, count in consolidated.outcomes.items():
                    outcomes[outcome] += count
                refusals.extend([r.memory_id, r.rule] for r in consolidated.refusals)

            decisions = []
            for memory_id in (m for ids in memory_ids for m in ids):
                decision = store.get_decision(memory_id)  # sem linha: recusada, ainda `pending`
                if decision is not None:
                    decisions.append([memory_id, decision.outcome, decision.target_id])
            heads = {head_id for head_id, _ in store.heads_list()}  # no momento das respostas
            # `flat_dated`: toda `memory` extraída, uma vez (`head`s e as que saíram da `surface`).
            not_heads = [m for ids in memory_ids for m in ids if m not in heads]
            answer_model = models["answer"]
            conditions: dict[str, dict] = {}
            for condition in (c for c in CONDITIONS if c in selected):
                if condition == AGENT_PLAIN:
                    # Chamada ao *harness* só da `agent_plain`: `list_heads` sem `triggers`, no
                    # mesmo banco; só a resposta conferida é a condição (a inicial não é julgada).
                    plain = answer_with_harness(
                        clients["answer"],
                        store,
                        question.question,
                        question.question_date,
                        with_triggers=False,
                    )
                    conditions[AGENT_PLAIN] = _checked(plain, answer_model)
                elif condition == AGENT:
                    # Uma só chamada ao *harness* dá as duas condições (§5.4): `agent` é a
                    # resposta inicial, com o uso só da fase de leitura (informativo, ver o
                    # comentário de `STAGES`); `agent_checked` é a conferida, com as duas fases.
                    began = clock()
                    harness = answer_with_harness(
                        clients["answer"], store, question.question, question.question_date
                    )
                    harness_seconds = clock() - began
                    read = harness.read
                    conditions[AGENT] = {
                        "answer": harness.initial,
                        **_usage(read.turns, read.input_tokens, read.output_tokens, answer_model),
                    }
                    conditions[AGENT_CHECKED] = _checked(harness, answer_model)
                    # Sem etapa de recuperação própria: a busca na memória (`search_heads`, os
                    # `open_*`) faz parte do leitor, que é a chamada inteira ao *harness*.
                    conditions[AGENT_CHECKED]["latency_seconds"] = _latency(harness_seconds)
                elif condition == FLAT_DATED:
                    context = build_context(store, condition, not_heads)
                    estimated = estimate_tokens(build_message(question, context))
                    if estimated > flat_limit:  # sem chamada: o juiz não recebe resposta dela
                        conditions[condition] = {
                            "status": NOT_RUN,
                            "answer": None,
                            "estimated_tokens": estimated,
                            **_usage(0, 0, 0, answer_model),
                        }
                        continue
                    began = clock()
                    answer = answer_question(
                        clients["answer"], question, context, SYSTEM_FLAT_DATED
                    )
                    conditions[condition] = {
                        "answer": answer.text,
                        "estimated_tokens": estimated,
                        **_usage(1, answer.input_tokens, answer.output_tokens, answer_model),
                        "latency_seconds": _latency(clock() - began),
                    }
            for condition in (c for c in SCALE_CONDITIONS if c in selected):
                if condition == COMPACTED:

                    def before_summary(calls: int, input_tokens: int, output_tokens: int) -> None:
                        # §5.7: o teto vale também antes de cada resumo, com o que a pergunta já
                        # gastou (extração, consolidação, respostas e os resumos anteriores).
                        total = spent + _spent_in_question(stages, conditions, models)
                        total += cost_usd(models["consolidation"], input_tokens, output_tokens)
                        if total > max_cost_usd:
                            raise CostCeilingError(total, max_cost_usd)

                    compacted = compact(
                        clients["consolidation"],
                        question.events,
                        compact_at=compact_at,
                        before_summary=before_summary,
                    )
                    compaction = {
                        "summaries": compacted.summaries,
                        "calls": compacted.summaries,
                        "input_tokens": compacted.input_tokens,
                        "output_tokens": compacted.output_tokens,
                    }
                    context = history_context(compacted)
                    extras = {"summaries": compacted.summaries, "sessions": len(compacted.sessions)}
                else:
                    assert condition == RAW_TRUNCATED
                    kept = truncate(question.events, compact_at=compact_at)
                    context = "\n\n".join(kept)
                    extras = {"sessions": len(kept)}
                answer = answer_from_history(clients["answer"], question, context)
                conditions[condition] = {
                    "answer": answer.text,
                    "estimated_tokens": estimate_tokens(context),
                    **extras,
                    **_usage(1, answer.input_tokens, answer.output_tokens, answer_model),
                }
            if RAG in selected:
                assert embedder is not None  # conferido no `run_eval`
                conditions[RAG] = _answer_rag(
                    question, clients["answer"], embedder, answer_model, clock
                )
            for entry in conditions.values():
                entry.setdefault("status", ANSWERED)
            began = clock()
            verdict = judge_question(
                clients["judge"],
                question,
                {c: e["answer"] for c, e in conditions.items() if e["status"] == ANSWERED},
            )
            judge_seconds = clock() - began
            _count(stages["judge"], 1, verdict.input_tokens, verdict.output_tokens)
    except (LLMError, IngestionError, StorageError, CompactionError) as error:
        raise EvalError(f"question {question.question_id}: {error}") from error

    for condition in selected:
        conditions[condition]["label"] = verdict.labels.get(condition)  # `None` se `not_run`
        if "latency_seconds" in conditions[condition]:  # um só juiz para todas as condições
            conditions[condition]["latency_seconds"]["judge"] = judge_seconds
        if condition != AGENT:  # a leitura do `agent` já está em `agent_checked`: conta uma vez
            _count(
                stages["answer"],
                conditions[condition]["calls"],
                conditions[condition]["input_tokens"],
                conditions[condition]["output_tokens"],
            )
    for stage, usage in stages.items():
        usage["cost_usd"] = cost_usd(models[stage], usage["input_tokens"], usage["output_tokens"])
    compaction["cost_usd"] = cost_usd(
        models["consolidation"], compaction["input_tokens"], compaction["output_tokens"]
    )
    result = {
        "question_id": question.question_id,
        "question_type": question.question_type,
        "is_abstention": question.abstention,
        "distractors": distractors,
        "full_sessions": dataset.full_sessions,
        "sample_sessions": dataset.sample_sessions,
        "session_ids": [event.source.removeprefix(SOURCE_PREFIX) for event in question.events],
        "raw_context": _raw_context(question),
        "event_ids": event_ids,
        "no_memory_events": no_memory_events,  # achado 23 da E11; igual ao hook da E10, D-E10-14
        "per_event": per_event,
        "heads": len(heads),
        "memory_ids": memory_ids,
        "decisions": decisions,
        "outcomes": outcomes,
        "refusals": refusals,
        "paraphrase_triggers": paraphrase_triggers,
        "discarded_memories": discarded_memories,
        "conditions": conditions,
        "asks_for": verdict.asks_for,
        "stages": stages,
        "compaction": compaction,
        "judge_seconds": judge_seconds,
        "cost_usd": sum(usage["cost_usd"] for usage in stages.values())
        + compaction["cost_usd"]
        + _embeddings_cost(conditions),
    }
    _write_json(folder / RESULT_NAME, result)
    return result


def _latency(reader: float, retrieval: float | None = None) -> dict:
    """Latência por etapa, em segundos (§5.5): o `judge` é preenchido depois da chamada dele, que é
    uma só por pergunta e vale para todas as condições."""
    return {"retrieval": retrieval, "reader": reader, "judge": None}


def _embeddings_cost(conditions: Mapping[str, dict]) -> float:
    """Custo dos *embeddings* da `rag` (tabela de preços), que o teto de custo também conta."""
    return sum(entry.get("embeddings", {}).get("cost_usd", 0.0) for entry in conditions.values())


def _answer_rag(
    question: Question,
    client: LLMClient,
    embedder: EmbedderLike,
    model: str,
    clock: Callable[[], float],
) -> dict:
    """Condição `rag` (PRD E11, §5.2): chunks das sessões da pergunta, *embeddings* dos chunks e da
    pergunta (com a instrução de D-E11-14, numa só chamada), BM25 + densa por RRF, contexto de até
    20 mil *tokens* e o mesmo leitor das outras condições. Falha de *embeddings* interrompe a
    pergunta (`EvalError`): nunca BM25 puro em silêncio. A latência de recuperação é a dos pedidos
    à API mais o cálculo local, sem a leitura do cache; com vetor do cache ela é `None`."""
    from llm_memory.evaluation import rag  # exige o extra `rag`: só se importa quando a `rag` roda
    from llm_memory.evaluation.embeddings import EmbeddingError

    try:
        began = clock()
        chunks = rag.chunk_events(question.events)
        local = clock() - began
        embedded = embedder.embed(
            [*(c.text for c in chunks), QUERY_INSTRUCTION + question.question]
        )
        began = clock()
        ranking = rag.rank_chunks(
            question.question, chunks, embedded.vectors[:-1], embedded.vectors[-1]
        )
        context = rag.build_context(ranking, chunks)
        local += clock() - began
    except (EmbeddingError, rag.RagError) as error:
        raise EvalError(f"question {question.question_id}: {error}") from error
    began = clock()
    answer = answer_question(client, question, context.text, SYSTEM_RAG, RAG_HEADER)
    reader = clock() - began
    return {
        "answer": answer.text,
        "estimated_tokens": context.tokens,
        "chunks_total": len(chunks),
        "chunks": [[chunk.session, chunk.position] for chunk in context.chunks],
        **_usage(1, answer.input_tokens, answer.output_tokens, model),
        "embeddings": {
            "model": embedder.model,
            "prompt_tokens": embedded.prompt_tokens,
            "cost_usd": cost_usd(embedder.model, embedded.prompt_tokens, 0),
            "api_cost_usd": embedded.cost_usd,
            "cached_vectors": embedded.cached_vectors,
            "api_vectors": embedded.api_vectors,
            "api_requests": embedded.api_requests,
            "api_seconds": embedded.api_seconds,
            "concurrency": embedder.concurrency,
        },
        "latency_seconds": _latency(
            reader, None if embedded.cached_vectors else local + embedded.api_seconds
        ),
    }


def _spent_in_question(
    stages: Mapping[str, dict], conditions: Mapping[str, dict], models: Mapping[str, str]
) -> float:
    """Custo da pergunta até aqui, antes do juiz: extração e consolidação (contadas na hora) e as
    respostas já dadas (o `agent` já está em `agent_checked`) com o uso devolvido pela API."""
    ingestion = sum(
        cost_usd(models[stage], stages[stage]["input_tokens"], stages[stage]["output_tokens"])
        for stage in ("extraction", "consolidation")
    )
    return ingestion + sum(e["cost_usd"] for c, e in conditions.items() if c != AGENT)


def _raw_context(question: Question) -> dict:
    """Tamanho do contexto bruto: o texto de todos os `event`s que entraram (§5.5)."""
    chars = sum(len(event.text) for event in question.events)
    return {"chars": chars, "tokens": tokens_for_chars(chars)}


def _checked(harness: HarnessAnswer, model: str) -> dict:
    """Condição da resposta conferida: a chamada inteira (leitura e conferência)."""
    read, check = harness.read, harness.check
    return {
        "answer": harness.final,
        **_usage(read.turns + check.turns, harness.input_tokens, harness.output_tokens, model),
        "limit": harness.limit,
        "read": _phase(read),
        "check": _phase(check),
    }


def _phase(phase: Phase) -> dict:
    return {"turns": phase.turns, "tool_calls": [list(call) for call in phase.tool_calls]}


def _group(result: dict) -> str:
    return "abstention" if result["is_abstention"] else result["asks_for"]


def _mean(total: float, count: int) -> float | None:
    return total / count if count else None


def _ran(results: list[dict], condition: str) -> list[dict]:
    """Os `conditions[condition]` das perguntas em que a condição rodou (sem as `not_run`)."""
    entries = (result["conditions"][condition] for result in results)
    return [entry for entry in entries if entry["status"] == ANSWERED]


def _summarize(
    results: list[dict],
    sha256: str,
    models: Mapping[str, str],
    date: str,
    distractors: int,
    haystack_sha256: str | None,
    dataset: Dataset,
    flat_limit: int,
    conditions: Sequence[str] = CONDITIONS,
    compact_at: int = COMPACT_AT,
) -> dict:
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
        for condition in conditions
    }
    by_stage = {
        stage: sum(result["stages"][stage]["cost_usd"] for result in results) for stage in STAGES
    }
    # `no_memory_events` (achado 23 da E11): `result.json` anterior à correção não traz a chave, e
    # antes dela toda sessão sem `memory` derrubava a pergunta, então esses têm zero sessões assim
    no_memory = sum(len(result.get("no_memory_events", [])) for result in results)
    # o custo das extrações sem `memory` já está em `stages["extraction"]`: entram na divisão
    events = sum(len(result["event_ids"]) for result in results) + no_memory
    consolidations = sum(result["stages"]["consolidation"]["calls"] for result in results)
    calls_by_stage = {
        stage: sum(result["stages"][stage]["calls"] for result in results) for stage in STAGES
    }
    per_event = [item for result in results for item in result["per_event"]]
    compaction = {
        "summaries": sum(result["compaction"]["summaries"] for result in results),
        "calls": sum(result["compaction"]["calls"] for result in results),
        "cost_usd": sum(result["compaction"]["cost_usd"] for result in results),
    }
    total = sum(by_stage.values()) + compaction["cost_usd"]
    with_rag = RAG in conditions
    embeddings_cost = sum(_embeddings_cost(result["conditions"]) for result in results)
    total += embeddings_cost
    with_plain = AGENT_PLAIN in conditions  # sem ela não há mudança nem objetivo O1 a medir
    changes = {
        "agent_plain_to_agent": _changes(results, AGENT_PLAIN, AGENT) if with_plain else None,
        "agent_to_agent_checked": _changes(results, AGENT, AGENT_CHECKED),
    }
    objective = None
    if with_plain:
        agent_plain_correct = sum(labels[AGENT_PLAIN][g][CORRECT] for g in GROUPS)
        agent_correct = sum(labels[AGENT][g][CORRECT] for g in GROUPS)
        worsened = changes["agent_plain_to_agent"]["worsened"]
        parts = {  # D-E8-8: (a) `agent` com tantos `correct` quanto `agent_plain`; (b) sem piora
            "agent_at_least_plain": agent_correct >= agent_plain_correct,
            "no_regression": worsened == 0,
        }
        objective = {
            "worsened": worsened,
            "agent_plain_correct": agent_plain_correct,
            "agent_correct": agent_correct,
            "parts": parts,
            "met": all(parts.values()),
        }
    summary = {
        "dataset_sha256": sha256,
        "date": date,
        "distractors": distractors,
        "haystack_sha256": haystack_sha256,
        "full_sessions": dataset.full_sessions,
        "sample_sessions": dataset.sample_sessions,
        "flat_limit": flat_limit,
        "compact_at": compact_at,
        "models": dict(models),
        "questions": {
            "total": len(results),
            "answerable": sum(not result["is_abstention"] for result in results),
            "abstention": sum(result["is_abstention"] for result in results),
            "current": sum(_group(result) == "current" for result in results),
            "previous": sum(_group(result) == "previous" for result in results),
        },
        "heads_per_question": _mean(sum(result["heads"] for result in results), len(results)),
        "sessions_per_question": _mean(
            sum(len(result["session_ids"]) for result in results), len(results)
        ),
        "raw_context_per_question": {
            unit: _mean(sum(result["raw_context"][unit] for result in results), len(results))
            for unit in ("chars", "tokens")
        },
        "not_run": {
            condition: len(results) - len(_ran(results, condition)) for condition in conditions
        },
        "labels": labels,
        "limit": {
            phase: sum(result["conditions"][AGENT_CHECKED]["limit"] == phase for result in results)
            for phase in ("read", "check")
        },
        "changes": changes,
        "input_tokens_per_answer": {
            condition: _mean(
                sum(entry["input_tokens"] for entry in _ran(results, condition)),
                len(_ran(results, condition)),
            )
            for condition in conditions
        },
        "outcomes": {
            outcome: sum(result["outcomes"][outcome] for result in results) for outcome in OUTCOMES
        },
        "refusals": sum(len(result["refusals"]) for result in results),
        "paraphrase_triggers": sum(result["paraphrase_triggers"] for result in results),
        "discarded_memories": sum(result["discarded_memories"] for result in results),
        "no_memory_events": no_memory,
        "calls": {"total": sum(calls_by_stage.values()), "by_stage": calls_by_stage},
        "compaction": compaction,
        "consolidation_cost_growth": {
            "threshold": SEARCH_THRESHOLD,
            "window": GROWTH_WINDOW,
            "limit": GROWTH_LIMIT,
            "by_question": [_growth(result) for result in results],
        },
        "cost_by_heads": _by_heads(per_event),
        "cost": {
            "total": total,
            "by_stage": by_stage,
            "compaction": compaction["cost_usd"],
            "extraction_per_event": _mean(by_stage["extraction"], events),
            "consolidation_per_call": _mean(by_stage["consolidation"], consolidations),
            "per_question": _mean(total, len(results)),
            "per_answer": {
                condition: _mean(
                    sum(entry["cost_usd"] for entry in _ran(results, condition)),
                    len(_ran(results, condition)),
                )
                for condition in conditions
            },
        },
        "objective": objective,
    }
    if with_rag:  # sem `rag` o resumo é o de antes da E11
        summary["cost"]["embeddings"] = embeddings_cost
        summary["comparison"] = paired.build(results, conditions)
    return summary


def _growth(result: dict) -> dict:
    """Meta (a) da D-E9-7 numa pergunta: média do custo da `consolidation` por `event` nos
    `GROWTH_WINDOW` primeiros e nos `GROWTH_WINDOW` últimos `event`s com `heads_before` acima de
    `SEARCH_THRESHOLD`, e a razão últimos/primeiros. Com menos de `2 * GROWTH_WINDOW` deles, ou com
    custo zero nos primeiros, não há medida: `ratio` e `within_limit` ficam `None`."""
    above = [
        item["consolidation"]["cost_usd"]
        for item in result["per_event"]
        if item["heads_before"] > SEARCH_THRESHOLD
    ]
    growth = {
        "question_id": result["question_id"],
        "events_above_threshold": len(above),
        "first_mean": None,
        "last_mean": None,
        "ratio": None,
        "within_limit": None,
    }
    if len(above) < 2 * GROWTH_WINDOW:
        return growth
    first = sum(above[:GROWTH_WINDOW]) / GROWTH_WINDOW
    last = sum(above[-GROWTH_WINDOW:]) / GROWTH_WINDOW
    growth["first_mean"], growth["last_mean"] = first, last
    if first > 0:
        growth["ratio"] = last / first
        growth["within_limit"] = growth["ratio"] <= GROWTH_LIMIT
    return growth


def _band_label(index: int) -> str:
    if index == 0:
        return f"0-{BAND_LIMITS[0]}"
    if index == len(BAND_LIMITS):
        return f"{BAND_LIMITS[-1] + 1}+"
    return f"{BAND_LIMITS[index - 1] + 1}-{BAND_LIMITS[index]}"


def _by_heads(per_event: list[dict]) -> list[dict]:
    """Custo da `consolidation` por `event`, em todas as perguntas, por faixa de `heads_before`
    (`BAND_LIMITS`): número de `event`s, custo médio e *tokens* médios de entrada."""
    bands: list[list[dict]] = [[] for _ in range(len(BAND_LIMITS) + 1)]
    for item in per_event:
        index = sum(item["heads_before"] > limit for limit in BAND_LIMITS)
        bands[index].append(item["consolidation"])
    return [
        {
            "band": _band_label(index),
            "events": len(usages),
            "cost_per_event": _mean(sum(u["cost_usd"] for u in usages), len(usages)),
            "input_tokens_per_event": _mean(sum(u["input_tokens"] for u in usages), len(usages)),
        }
        for index, usages in enumerate(bands)
    ]


def _changes(results: list[dict], first: str, second: str) -> dict[str, int]:
    """Rótulos que mudaram da condição `first` para `second`, em todas as perguntas: `worsened` era
    `correct` e deixou de ser; `improved` não era e passou a ser; `same` mesmo rótulo; `other`
    mudou entre dois rótulos que não são `correct` (por exemplo `wrong` para `abstained`)."""
    changes = dict.fromkeys(("improved", "worsened", "same", "other"), 0)
    for result in results:
        before = result["conditions"][first]["label"]
        after = result["conditions"][second]["label"]
        if before == after:
            changes["same"] += 1
        elif before == CORRECT:
            changes["worsened"] += 1
        elif after == CORRECT:
            changes["improved"] += 1
        else:
            changes["other"] += 1
    return changes


def format_summary(summary: dict) -> str:
    """Tabela de texto do resumo, para a `stdout` do `eval` (§5.7)."""
    questions = summary["questions"]
    lines = [
        f"Dataset SHA-256: {summary['dataset_sha256']}",
        f"Date: {summary['date']}",
        f"Distractors per question: {summary['distractors']}"
        + (f" (haystack SHA-256: {summary['haystack_sha256']})" if summary["distractors"] else ""),
        f"Sessions: {'whole (User/Assistant)' if summary['full_sessions'] else 'user turns only'}"
        + (
            f", sample of {summary['sample_sessions']} per question"
            if summary["sample_sessions"] is not None
            else ", all sessions"
        ),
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
    changes = summary["changes"]
    lines += [
        "",
        f"Mean heads per question: {_decimal(summary['heads_per_question'])}",
        f"Mean sessions per question: {_decimal(summary['sessions_per_question'])}; raw context "
        f"per question: {_number(summary['raw_context_per_question']['chars'])} characters, "
        f"{_number(summary['raw_context_per_question']['tokens'])} estimated tokens",
        (
            f"Not run (message above {summary['flat_limit']} estimated tokens): "
            + ", ".join(f"{c} {n}" for c, n in summary["not_run"].items() if n)
            if any(summary["not_run"].values())
            else "Not run: none"
        ),
        f"Harness limit reached: {summary['limit']['read']} in the read phase, "
        f"{summary['limit']['check']} in the check phase, of {questions['total']} questions",
        *(
            f"{name}: {change['improved']} improved, {change['worsened']} worsened, "
            f"{change['same']} same, {change['other']} other change (between two labels that are "
            "not correct)"
            for name, change in (
                ("Agent_plain to agent", changes["agent_plain_to_agent"]),
                ("Agent to agent_checked", changes["agent_to_agent_checked"]),
            )
            if change is not None
        ),
        "Mean input tokens per answer: "
        + ", ".join(f"{c} {_number(v)}" for c, v in summary["input_tokens_per_answer"].items()),
        "Outcomes: "
        + ", ".join(f"{outcome} {count}" for outcome, count in summary["outcomes"].items())
        + f" (refusals: {summary['refusals']})",
        f"Extraction: {summary['paraphrase_triggers']} triggers marked as paraphrase, "
        f"{summary['discarded_memories']} memories discarded, "
        f"{summary['no_memory_events']} sessions with no memory extracted",
        f"Calls: total {summary['calls']['total']}, "
        + ", ".join(f"{stage} {count}" for stage, count in summary["calls"]["by_stage"].items()),
        "Cost (US$): "
        + ", ".join(f"{stage} {value:.4f}" for stage, value in cost["by_stage"].items())
        + (f", compaction {cost['compaction']:.4f}" if COMPACTED in summary["labels"] else "")
        + f", total {cost['total']:.4f}",
        *(
            [
                f"Compaction: {summary['compaction']['summaries']} summaries (window "
                f"{summary['compact_at']} estimated tokens), cost US$ "
                f"{summary['compaction']['cost_usd']:.4f}, apart from the answers"
            ]
            if COMPACTED in summary["labels"]
            else []
        ),
        f"Cost per event (extraction): {_money(cost['extraction_per_event'])}; "
        f"per consolidation call: {_money(cost['consolidation_per_call'])}; "
        f"per question: {_money(cost['per_question'])}",
        *_growth_lines(summary["consolidation_cost_growth"]),
        "Consolidation cost by heads before the event (band: events, cost per event, input "
        "tokens per event): "
        + "; ".join(
            f"{band['band']}: {band['events']}, {_money(band['cost_per_event'])}, "
            f"{_number(band['input_tokens_per_event'])}"
            for band in summary["cost_by_heads"]
        ),
        "Cost per answer: "
        + ", ".join(f"{c} {_money(v)}" for c, v in cost["per_answer"].items())
        + f" ({AGENT_PLAIN} is its own call; agent is the read phase, already inside "
        f"{AGENT_CHECKED}: do not add those two)",
        *(
            [f"Embeddings cost (rag, already in the total): {_money(cost['embeddings'])}"]
            if "embeddings" in cost
            else []
        ),
        *(
            [
                f"Objective O1: {'met' if objective['met'] else 'not met'} "
                f"(a: agent correct {objective['agent_correct']} vs agent_plain correct "
                f"{objective['agent_plain_correct']}, needs at least as many; b: correct in "
                f"agent_plain that stopped being correct in agent {objective['worsened']}, "
                "limit 0)"
            ]
            if objective is not None
            else [f"Objective O1: not measured ({AGENT_PLAIN} did not run)"]
        ),
    ]
    if "comparison" in summary:
        lines += paired.comparison_lines(summary["comparison"])
    return "\n".join(lines)


def _growth_lines(growth: dict) -> list[str]:
    lines = [
        f"Consolidation cost growth (D-E9-7 goal a): mean cost per event in the last "
        f"{growth['window']} events over the first {growth['window']} above "
        f"{growth['threshold']} heads, limit {growth['limit']}"
    ]
    for item in growth["by_question"]:
        if item["ratio"] is None:
            reason = (
                f"{item['events_above_threshold']} events above {growth['threshold']} heads, "
                f"needs at least {2 * growth['window']}"
                if item["events_above_threshold"] < 2 * growth["window"]
                else "zero cost in the first events"
            )
            lines.append(f"  {item['question_id']}: not measured ({reason})")
        else:
            lines.append(
                f"  {item['question_id']}: first {_money(item['first_mean'])}, last "
                f"{_money(item['last_mean'])}, ratio {item['ratio']:.2f}, "
                f"{'within' if item['within_limit'] else 'above'} the limit of {growth['limit']}"
            )
    return lines


def _row(values: Sequence[object]) -> str:
    return "".join(f"{value!s:>11}" for value in values)


def _money(value: float | None) -> str:
    return "n/a" if value is None else f"US$ {value:.4f}"


def _number(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0f}"


def _decimal(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1f}"
