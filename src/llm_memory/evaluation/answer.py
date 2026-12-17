"""Leitor da E5a/E5b (PRD E5b, §5.6, D-E5a-5, D-E5b-3): responde com as `memory` de `flat_dated`.

`flat_dated` recebe toda `memory` extraída, uma vez (os `head`s e as que saíram da `surface`),
cada uma precedida da data do `event` que a criou e em ordem de data; cada `memory` traz `title` e
`excerpts`. A mensagem só tem a data da pergunta, as `memory` e a pergunta: o leitor nunca recebe
a evidência nem a resposta esperada. (As condições `agent_plain`, `agent` e `agent_checked` vêm do
*harness*, em `harness.py`.)
"""

import math
from collections.abc import Collection
from dataclasses import dataclass

from llm_memory.evaluation.dataset import Question
from llm_memory.llm import LLMClient
from llm_memory.storage.store import Store

AGENT_PLAIN = "agent_plain"
AGENT = "agent"
AGENT_CHECKED = "agent_checked"
FLAT_DATED = "flat_dated"
CONDITIONS = (AGENT_PLAIN, AGENT, AGENT_CHECKED, FLAT_DATED)
# M9.5 (§5.6): alternativas simples à memória, `compacted` e `raw_truncated`, que só rodam quando
# o `eval` as recebe (`scale_conditions`).
COMPACTED = "compacted"
RAW_TRUNCATED = "raw_truncated"
SCALE_CONDITIONS = (COMPACTED, RAW_TRUNCATED)
# M11.3 (PRD E11): `rag`, a alternativa clássica (BM25 + *embeddings* + RRF) com o mesmo leitor; só
# roda quando o `eval` a recebe, e exige o extra `rag` e a `OPENROUTER_API_KEY`.
RAG = "rag"
ALL_CONDITIONS = (*CONDITIONS, *SCALE_CONDITIONS, RAG)
# D-E9-5 e D-E9-12: `flat_dated` não roda se a mensagem passa de 200 mil *tokens* estimados.
FLAT_LIMIT = 200_000
CHARS_PER_TOKEN = 3  # estimativa conservadora (§5.5): caracteres ÷ 3
SYSTEM = (
    "Answer the user's question using only the memories below, which are what you remember about "
    "the user. Be brief: one short sentence with the answer. If the memories do not contain the "
    "answer, say you don't know."
)
SYSTEM_FLAT_DATED = SYSTEM + " When memories contradict each other, the more recent ones prevail."
# D-E9-15 (PRD E9): `SYSTEM` próprio da `compacted` e da `raw_truncated`, cujo contexto é histórico
# de conversa (resumo e sessões), não memórias.
SYSTEM_HISTORY = (
    "Answer the user's question using only the conversation history below: a summary of the "
    "earlier sessions, if there is one, followed by the most recent sessions. Be brief: one short "
    "sentence with the answer. If the history does not contain the answer, say you don't know. "
    "When the history contradicts itself, the more recent information prevails."
)
# D-E11-17 (PRD E11): instrução própria do leitor da `rag`, cujo contexto são trechos de conversa
# recuperados e mostrados em ordem de data.
SYSTEM_RAG = (
    "Answer the user's question using only the conversation excerpts below, retrieved from the "
    "user's past sessions and shown in date order. Be brief: one short sentence with the answer. "
    "If the excerpts do not contain the answer, say you don't know. When the excerpts contradict "
    "each other, the more recent information prevails."
)
RAG_HEADER = "Conversation excerpts"
SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class Answer:
    text: str
    input_tokens: int
    output_tokens: int


def build_context(store: Store, condition: str, memory_ids: Collection[int]) -> str:
    """Contexto de `flat_dated` (os `head`s e as `memories` `memory_ids`, as que saíram da
    `surface`, em ordem de data e `id`). `ValueError` se a condição não é `flat_dated`, se um `id`
    não é uma `memory` fora da `surface` ou se o `event` que criou uma `memory` não tem
    `occurred_at`."""
    if condition != FLAT_DATED:
        raise ValueError(f"unknown condition {condition!r}")
    titles = dict(store.heads_list())
    for memory_id in memory_ids:
        memory = store.get_memory(memory_id)
        if memory is None or memory_id in titles:
            raise ValueError(f"memory {memory_id} is not a memory outside the surface")
        titles[memory_id] = memory.title
    dates = {memory_id: _creation_date(store, memory_id) for memory_id in titles}
    return _block(store, titles, sorted(titles, key=lambda i: (dates[i], i)), dates)


def _creation_date(store: Store, memory_id: int) -> str:
    """Data (`AAAA-MM-DD`) do `event` que criou a `memory`: o do `trigger` de menor `event_id`."""
    event_id = min(trigger.event_id for trigger in store.triggers_of(memory_id))
    occurred_at = store.get_event(event_id).occurred_at
    if not occurred_at:
        raise ValueError(f"event {event_id} of memory {memory_id} has no occurred_at")
    return occurred_at[:10]


def _block(store: Store, titles: dict[int, str], ids: list[int], dates: dict[int, str]) -> str:
    lines = []
    for memory_id in ids:
        excerpts = [e for trigger in store.triggers_of(memory_id) for e in trigger.excerpts]
        label = f"[{memory_id}] ({dates[memory_id]})"
        lines.append(f"{label} {titles[memory_id]}\n    excerpts: {' | '.join(excerpts)}")
    return "\n".join(lines)


def tokens_for_chars(chars: int) -> int:
    """Estimativa de *tokens* de `chars` caracteres: ÷ 3, arredondada para cima (§5.5)."""
    return math.ceil(chars / CHARS_PER_TOKEN)


def estimate_tokens(text: str) -> int:
    """Estimativa de *tokens* de `text` (§5.5)."""
    return tokens_for_chars(len(text))


def build_message(question: Question, context: str, header: str = "Memories") -> str:
    """Mensagem do leitor: da pergunta só saem `question_date` e `question`."""
    return (
        f"Today is {question.question_date}.\n\n{header}:\n{context}\n\n"
        f"Question: {question.question}"
    )


def answer_question(
    client: LLMClient,
    question: Question,
    context: str,
    system: str = SYSTEM,
    header: str = "Memories",
) -> Answer:
    """Uma chamada ao leitor com o `system` e o cabeçalho do contexto da condição."""
    message = build_message(question, context, header)
    reply = client.complete_json(
        system=system, messages=[{"role": "user", "content": message}], schema=SCHEMA
    )
    return Answer(reply.data["answer"], reply.input_tokens, reply.output_tokens)
