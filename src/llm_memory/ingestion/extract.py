"""Extração das `memory` por LLM, com conferência literal e novas tentativas (PRD E2, §5.5).

O `prompt` é o da M2.1 com o `title` da M6.2 (D-E6-6); o JSON Schema é o da M2.1. A conferência é
do código (`verify_memories`); uma `memory` recusada volta ao LLM na mesma conversa, no máximo
`MAX_RETRIES` vezes (D-E2-5), e depois é descartada. Uma `description` com palavra fora do trecho
também pede nova tentativa, mas persistindo a `memory` é gravada com `paraphrase` (D-E8-15).
Nenhuma mensagem aqui repete texto de `event`, `title`, `description` ou `excerpt`.
"""

import json
from dataclasses import dataclass

from llm_memory.ingestion.verify import (
    DESCRIPTION_FOREIGN_WORDS,
    Memory,
    Refusal,
    Verification,
    verify_memories,
)
from llm_memory.llm import LLMClient

MAX_RETRIES = 2

SYSTEM_PROMPT = """You extract long-term memories from the text of an event (a conversation, a note, a message).

Return every fact about people, places, things or decisions that is worth remembering later, one memory per fact. Ignore small talk and facts with no lasting value. If nothing is worth remembering, still return the single most useful fact.

For each memory:
- "title": one simple sentence, always in English even when the text is in another language, with subject, verb and object that stands on its own: use names, never pronouns or "the speaker" (when the author writes in the first person and is not named, write "The user"). The title must state every value its excerpts give (number, amount, duration, time, frequency, price, name, place) and, when the text tells occurrences apart, which one it is (for example the date or name of a trip); no other dates. One fact per memory: an excerpt whose value is not in the title belongs to another memory. Examples: "Ana lives in Santos.", "The user has had the cat Luna for about 9 months."
- "description": a terse synthesis of the excerpts. Use only words that appear in the excerpts or in the title: no paraphrase, no synonyms, no labels (such as "location", "purpose", "interest"), and nothing taken from the rest of the event. Write only the needed facts as segments separated by ";", without articles (a, an, the) or linking verbs (is, are, was, were, be). Start with when it happened if the excerpts say it (for example "17 jan 2020"); then subject, verb and complement ("Ana moved Rio de Janeiro"); then values and qualifiers from the excerpts (amount, duration, period, occurrence, place). Example: "17 jan 2020;Ana moved Rio de Janeiro". More detail than the title comes from more segments, never from words not in the excerpts.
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
    if refusal.bad_excerpts:
        return "excerpts not literal"
    return "invalid description"


def _retry_line(refusal: Refusal) -> str:
    parts = []
    if refusal.title_error is not None:
        parts.append("invalid title")
    if refusal.no_excerpts:
        parts.append("no excerpts")
    if refusal.bad_excerpts:
        numbers = ", ".join(str(index) for index in refusal.bad_excerpts)
        parts.append(f"excerpts {numbers} are not exact copies")
    if refusal.description_error is not None:
        parts.append(refusal.description_error)
    return f"memory {refusal.position}: " + "; ".join(parts)


def _retry_message(verification: Verification) -> str:
    lines_by_position = {
        position: f"memory {position}: {DESCRIPTION_FOREIGN_WORDS}"
        for position in verification.paraphrased
    }
    lines_by_position.update({r.position: _retry_line(r) for r in verification.refusals})
    lines = "\n".join(lines_by_position[position] for position in sorted(lines_by_position))
    return (
        f"Some memories did not pass the checks:\n{lines}\n"
        "Return all memories again in the same order, copying each excerpt exactly from the "
        "event text (or choosing other spans that are exact copies) and writing each description "
        "only with words from its excerpts or its title."
    )


def extract(client: LLMClient, text: str) -> ExtractionResult:
    """Extrai e confere as `memory` de `text` (já normalizado por `normalize_event_text`).

    1.ª chamada com `<event>`; se `verify_memories` recusar alguma, até `MAX_RETRIES` novas
    tentativas na mesma conversa, sempre com a lista inteira de volta; `description` com palavra
    fora (`paraphrased`) também pede nova tentativa. O que continua recusado depois delas é
    descartado (D-E2-5); o que continua só com paráfrase é aceito marcado (D-E8-15). Falha do
    cliente (`LLMError`) sobe sem tratamento.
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
        if not (verification.refusals or verification.paraphrased) or calls > MAX_RETRIES:
            break
        messages = [
            *messages,
            {"role": "assistant", "content": json.dumps(reply.data, ensure_ascii=False)},
            {"role": "user", "content": _retry_message(verification)},
        ]
    return ExtractionResult(
        memories=verification.memories,
        discarded=len(verification.refusals),
        discard_reasons=tuple(sorted({_reason(r) for r in verification.refusals})),
        calls=calls,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
