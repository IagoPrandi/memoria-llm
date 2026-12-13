"""Consolidação mínima da E5a (PRD E5a, §5.4; RF-11 parcial, RF-15, D-E5a-8).

DESCARTÁVEL (D-E5a-2): existe só para a medição antecipada da E5a. A consolidação de verdade é a
da E3, que apaga ou substitui este módulo. Faz uma coisa: depois de cada `ingest`, pergunta ao
modelo se cada `memory` nova torna obsoleto exatamente um `head` de `event`s anteriores e grava o
`supersede`. Nada de `merge`, `branch` nem `late event`; `new root` não é gravado como nada (a
`memory` nova só segue como `head`, ainda não consolidada).

O *schema* de cada chamada traz um `enum` com os `id`s válidos (achado 14), mas quem confere as
regras é este código: o modelo pode errar, e o `FakeClient` não aplica `enum`.
"""

from dataclasses import dataclass

from llm_memory.llm import LLMClient
from llm_memory.storage.store import Store

SYSTEM = """You maintain a long-term memory. Each memory is a short English sentence with the excerpts that justify it.
Below are NEW memories, just extracted from one event, and EXISTING memories from earlier events.
For each new memory, decide whether it makes exactly one existing memory obsolete: the new memory gives the current value of the same fact (a changed number, place, status, preference or plan), so the existing one is no longer true.
Answer with the id of that existing memory, or an empty string when the new memory adds a different fact, refines without contradicting, or you are unsure.
Never pick an existing memory that is merely on the same topic."""  # noqa: E501
FINAL_INSTRUCTION = "Return one decision per new memory, using the numbers in brackets as ids."


@dataclass(frozen=True)
class ConsolidationResult:
    supersedes: tuple[tuple[int, int], ...]  # (`head` superado, `memory` nova), na ordem aplicada
    new_roots: tuple[int, ...]  # `memory` novas que não superaram nada, por `id`
    ignored: int  # decisões do modelo que as regras recusaram
    calls: int
    input_tokens: int
    output_tokens: int


def consolidate_event(store: Store, client: LLMClient, event_id: int) -> ConsolidationResult:
    """Consolida as `memory` do `event` `event_id` contra os `head`s dos `event`s anteriores.

    `ValueError` se o `event` não tem nenhum `head` (o `ingest` sempre deixa ao menos um).
    """
    titles = dict(store.heads_list())
    new_ids: list[int] = []
    candidate_ids: list[int] = []
    for head_id in titles:
        from_this_event = any(t.event_id == event_id for t in store.triggers_of(head_id))
        # Os `head`s do próprio `event` são `siblings` (RF-15): nunca candidatos.
        (new_ids if from_this_event else candidate_ids).append(head_id)
    if not new_ids:
        raise ValueError(f"event {event_id} has no head to consolidate")
    if not candidate_ids:
        return ConsolidationResult((), tuple(new_ids), 0, 0, 0, 0)

    reply = client.complete_json(
        system=SYSTEM,
        messages=[{"role": "user", "content": _message(store, titles, new_ids, candidate_ids)}],
        schema=_schema(new_ids, candidate_ids),
    )
    new_by_text = {str(head_id): head_id for head_id in new_ids}
    candidate_by_text = {str(head_id): head_id for head_id in candidate_ids}
    superseded: list[tuple[int, int]] = []
    ignored = 0
    used_old: set[int] = set()
    used_new: set[int] = set()
    for decision in reply.data["decisions"]:
        new = new_by_text.get(decision["memory"])
        if new is None or new in used_new:
            ignored += 1
            continue
        if decision["supersedes"] == "":
            continue  # `new root`
        old = candidate_by_text.get(decision["supersedes"])
        if old is None or old in used_old:
            ignored += 1
            continue
        store.exit_surface(old, kind="superseded", successor=new, linked_by="ingestion")
        superseded.append((old, new))
        used_old.add(old)
        used_new.add(new)
    return ConsolidationResult(
        supersedes=tuple(superseded),
        new_roots=tuple(head_id for head_id in new_ids if head_id not in used_new),
        ignored=ignored,
        calls=1,
        input_tokens=reply.input_tokens,
        output_tokens=reply.output_tokens,
    )


def _block(store: Store, titles: dict[int, str], ids: list[int]) -> str:
    lines = []
    for head_id in ids:
        excerpts = [e for trigger in store.triggers_of(head_id) for e in trigger.excerpts]
        lines.append(f"[{head_id}] {titles[head_id]}\n    excerpts: {' | '.join(excerpts)}")
    return "\n".join(lines)


def _message(
    store: Store, titles: dict[int, str], new_ids: list[int], candidate_ids: list[int]
) -> str:
    return (
        f"NEW memories:\n{_block(store, titles, new_ids)}\n\n"
        f"EXISTING memories:\n{_block(store, titles, candidate_ids)}\n\n{FINAL_INSTRUCTION}"
    )


def _schema(new_ids: list[int], candidate_ids: list[int]) -> dict:
    """*Schema* da chamada: `memory` só aceita `id`s novos; `supersedes`, candidatos ou `""`."""
    decision = {
        "type": "object",
        "properties": {
            "memory": {"type": "string", "enum": [str(head_id) for head_id in new_ids]},
            "supersedes": {
                "type": "string",
                "enum": [str(head_id) for head_id in candidate_ids] + [""],
            },
        },
        "required": ["memory", "supersedes"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"decisions": {"type": "array", "items": decision}},
        "required": ["decisions"],
        "additionalProperties": False,
    }
