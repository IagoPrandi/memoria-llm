"""Extração das `memory` por LLM, com conferência literal e novas tentativas (PRD E2, §5.5).

O `prompt` é o da M2.1 com o `title` da M6.2 (D-E6-6); o JSON Schema é o da M2.1. A conferência é
do código (`verify_memories`); uma `memory` recusada volta ao LLM na mesma conversa, no máximo
`MAX_RETRIES` vezes (D-E2-5), e depois é descartada.
Nenhuma mensagem aqui repete texto de `event`, `title` ou `excerpt`.
"""

import json
from dataclasses import dataclass

from llm_memory.ingestion.verify import Memory, Refusal, Verification, verify_memories
from llm_memory.llm import LLMClient

MAX_RETRIES = 2

SYSTEM_PROMPT = """You extract long-term memories from the text of an event (a conversation, a note, a message).

Return every fact about people, places, things or decisions that is worth remembering later, one memory per fact. Ignore small talk and facts with no lasting value. If nothing is worth remembering, still return the single most useful fact.

For each memory:
- "title": one simple sentence, always in English even when the text is in another language, with subject, verb and object that stands on its own: use names, never pronouns or "the speaker" (when the author writes in the first person and is not named, write "The user"). The title must state every value its excerpts give (number, amount, duration, time, frequency, price, name, place) and, when the text tells occurrences apart, which one it is (for example the date or name of a trip); no other dates. One fact per memory: an excerpt whose value is not in the title belongs to another memory. Examples: "Ana lives in Santos.", "The user has had the cat Luna for about 9 months."
- "excerpts": the pieces of the event text that justify the title. Copy each piece EXACTLY as it appears in the text, character by character, in the language of the text: same spelling, typos, accents, punctuation, quotes, spaces and line breaks. Do not translate, fix, summarize or join pieces; each excerpt must be one contiguous span of the text. Prefer short spans (a clause or a sentence)."""  # noqa: E501

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["memories"],
    "properties": {
        "memories": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["title", "description", "excerpts"],
                "properties": {
                    "title": {"type": "string"},
                    "description": {
                        "type": "string",
                        "description": "terse synthesis of the excerpts",
                    },
                    "excerpts": {"type": "array", "items": {"type": "string"}},
                },
            },
        }
    },
}


@dataclass(frozen=True)
class ExtractionResult:
    memories: tuple[Memory, ...]  # aceitas e conferidas, com `title`s iguais já unidos
    discarded: int  # `memory` que continuaram recusadas depois das novas tentativas
    discard_reasons: tuple[str, ...]  # motivos distintos, em ordem alfabética; sem texto
    calls: int
    input_tokens: int
    output_tokens: int


def _reason(refusal: Refusal) -> str:
    if refusal.title_error is not None:
        return "invalid title"
    if refusal.no_excerpts:
        return "no excerpts"
    return "excerpts not literal"


def _retry_line(refusal: Refusal) -> str:
    prefix = f"memory {refusal.position}: "
    if refusal.no_excerpts:
        return prefix + "no excerpts"
    if refusal.bad_excerpts:
        numbers = ", ".join(str(index) for index in refusal.bad_excerpts)
        return prefix + f"excerpts {numbers} are not exact copies"
    # *M2.3:* recusada só pelo `title` (nenhum `excerpt` a corrigir).
    return prefix + "invalid title"


def _retry_message(refusals: tuple[Refusal, ...]) -> str:
    lines = "\n".join(_retry_line(refusal) for refusal in refusals)
    return (
        f"Some excerpts are not exact copies of the event text:\n{lines}\n"
        "Return all memories again in the same order, copying those excerpts exactly from the "
        "event text (or choosing other spans that are exact copies)."
    )


def extract(client: LLMClient, text: str) -> ExtractionResult:
    """Extrai e confere as `memory` de `text` (já normalizado por `normalize_event_text`).

    1.ª chamada com `<event>`; se `verify_memories` recusar alguma, até `MAX_RETRIES` novas
    tentativas na mesma conversa, sempre com a lista inteira de volta. O que continua recusado
    depois delas é descartado (D-E2-5). Falha do cliente (`LLMError`) sobe sem tratamento.
    """
    messages: list[dict] = [{"role": "user", "content": f"<event>\n{text}\n</event>"}]
    input_tokens = output_tokens = calls = 0
    verification: Verification
    while True:
        reply = client.complete_json(system=SYSTEM_PROMPT, messages=messages, schema=SCHEMA)
        calls += 1
        input_tokens += reply.input_tokens
        output_tokens += reply.output_tokens
        drafts = [
            (item["title"], item["description"], item["excerpts"])
            for item in reply.data["memories"]
        ]
        verification = verify_memories(text, drafts)
        if not verification.refusals or calls > MAX_RETRIES:
            break
        messages = [
            *messages,
            {"role": "assistant", "content": json.dumps(reply.data, ensure_ascii=False)},
            {"role": "user", "content": _retry_message(verification.refusals)},
        ]
    return ExtractionResult(
        memories=verification.memories,
        discarded=len(verification.refusals),
        discard_reasons=tuple(sorted({_reason(r) for r in verification.refusals})),
        calls=calls,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
