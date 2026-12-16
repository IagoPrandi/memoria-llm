"""Compactação e contexto truncado da E9 (PRD E9, §5.6, M9.5, D-E9-10 e D-E9-11): alternativas
simples à memória, para o mesmo histórico e o mesmo orçamento.

`compacted`: as sessões entram em ordem de data, cada uma precedida de `Session date: <data>`; o
contexto acumulado é `[resumo anterior] + sessões desde o resumo`. Antes de acrescentar uma sessão
que faria o contexto passar de `COMPACT_AT` *tokens* estimados, uma chamada resume o contexto
acumulado (no máximo `SUMMARY_MAX` *tokens* de saída) e o resumo substitui tudo. A compactação não
conhece a pergunta: `compact` não a recebe, e a mensagem do resumo é só o contexto acumulado.

`raw_truncated`: as sessões mais recentes, inteiras, que cabem em `COMPACT_AT`, em ordem de data.

As duas respondem com a mesma mensagem (`answer_from_history`). Uma sessão que sozinha passa de
`COMPACT_AT` não cabe em nenhuma das duas: é `CompactionError`, nunca um texto cortado.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from llm_memory.evaluation.answer import (
    SCHEMA,
    SYSTEM_HISTORY,
    Answer,
    estimate_tokens,
    tokens_for_chars,
)
from llm_memory.evaluation.dataset import Question, SessionEvent
from llm_memory.llm import LLMClient

COMPACT_AT = 150_000  # D-E9-10: 75% do orçamento de 200 mil *tokens* da D-E9-12
SUMMARY_MAX = 10_000  # D-E9-10: *tokens* de saída do resumo (`max_tokens` da chamada)
SUMMARY_PROMPT = (
    "You are compacting a long conversation history between a user and an assistant so that it can "
    "be continued later. You do not know what will be asked. Write a summary that keeps every fact "
    "the user shared about themselves and their life: names, places, dates, amounts, quantities, "
    "durations, purchases, events, preferences, and every change to a fact (old value, new value, "
    "and when). Keep facts from the earlier summary unless the newer sessions change them. Be "
    "dense and factual; no commentary."
)
SUMMARY_SCHEMA = {
    "type": "object",
    "properties": {"summary": {"type": "string"}},
    "required": ["summary"],
    "additionalProperties": False,
}
SEPARATOR = "\n\n"


class CompactionError(Exception):
    """Uma sessão sozinha passa de `COMPACT_AT`; a mensagem traz só contagens."""


@dataclass(frozen=True)
class Compacted:
    summary: str | None  # o último resumo; `None` se nenhuma sessão estourou `COMPACT_AT`
    sessions: tuple[str, ...]  # as sessões depois dele (`Session date: …`), em ordem de data
    summaries: int  # chamadas de resumo feitas
    input_tokens: int
    output_tokens: int


def session_block(event: SessionEvent) -> str:
    """A sessão como a memória a ingere (`event.text`), precedida de `Session date: <data>`."""
    return f"Session date: {event.occurred_at[:10]}\n{event.text}"


def _blocks(events: Sequence[SessionEvent]) -> list[str]:
    """Os blocos em ordem de data (a ordem de chegada se mantém em empate)."""
    return [session_block(e) for e in sorted(events, key=lambda e: e.occurred_at)]


def _too_big(block: str, compact_at: int) -> CompactionError:
    size = estimate_tokens(block)
    return CompactionError(
        f"a session of {size} estimated tokens is above the limit of {compact_at}: it does not fit"
    )


def _context(summary: str | None, blocks: Sequence[str]) -> str:
    """O contexto acumulado: o resumo anterior (se há) e as sessões depois dele."""
    parts = [] if summary is None else [f"Summary of the earlier conversation:\n{summary}"]
    return SEPARATOR.join([*parts, *blocks])


def compact(
    client: LLMClient,
    events: Sequence[SessionEvent],
    *,
    compact_at: int = COMPACT_AT,
    before_summary: Callable[[int, int, int], None] = lambda calls, input, output: None,
) -> Compacted:
    """Acumula as sessões e resume antes de uma delas passar o contexto de `compact_at`.

    `before_summary(chamadas, input_tokens, output_tokens)` roda antes de cada resumo, com o uso
    da compactação até ali (o teto de custo do `eval`, §5.7); o que ele levantar sobe.
    `CompactionError` se uma sessão passa sozinha de `compact_at`; `LLMError` sobe como vem.
    """
    summary: str | None = None
    pending: list[str] = []
    summaries = input_tokens = output_tokens = 0
    for block in _blocks(events):
        if estimate_tokens(block) > compact_at:
            raise _too_big(block, compact_at)
        if pending and estimate_tokens(_context(summary, [*pending, block])) > compact_at:
            before_summary(summaries, input_tokens, output_tokens)
            reply = client.complete_json(
                system=SUMMARY_PROMPT,
                messages=[{"role": "user", "content": _context(summary, pending)}],
                schema=SUMMARY_SCHEMA,
                max_tokens=SUMMARY_MAX,
            )
            summary = reply.data["summary"]
            pending = []
            summaries += 1
            input_tokens += reply.input_tokens
            output_tokens += reply.output_tokens
        pending.append(block)
    return Compacted(summary, tuple(pending), summaries, input_tokens, output_tokens)


def history_context(compacted: Compacted) -> str:
    """Contexto de resposta da `compacted`: o último resumo e as sessões depois dele."""
    return _context(compacted.summary, compacted.sessions)


def truncate(events: Sequence[SessionEvent], *, compact_at: int = COMPACT_AT) -> list[str]:
    """`raw_truncated`: as sessões mais recentes, inteiras, que cabem em `compact_at` *tokens*
    estimados, em ordem de data. Para na primeira (da mais recente para a mais antiga) que não
    cabe: sem lacunas. `CompactionError` se nem a mais recente cabe sozinha."""
    kept: list[str] = []
    chars = 0
    for block in reversed(_blocks(events)):
        chars_with = chars + len(block) + (len(SEPARATOR) if kept else 0)
        if tokens_for_chars(chars_with) > compact_at:
            if not kept:
                raise _too_big(block, compact_at)
            break
        kept.insert(0, block)
        chars = chars_with
    return kept


def answer_from_history(client: LLMClient, question: Question, context: str) -> Answer:
    """Uma chamada de resposta com o histórico (`compacted` e `raw_truncated`): a data da pergunta,
    o contexto e a pergunta, com o `SYSTEM` da `flat_dated` sem a frase das memórias."""
    message = (
        f"Today is {question.question_date}.\n\nConversation history:\n{context}\n\n"
        f"Question: {question.question}"
    )
    reply = client.complete_json(
        system=SYSTEM_HISTORY, messages=[{"role": "user", "content": message}], schema=SCHEMA
    )
    return Answer(reply.data["answer"], reply.input_tokens, reply.output_tokens)
