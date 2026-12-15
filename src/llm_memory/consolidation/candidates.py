"""Passo 1 da `consolidation` (PRD E3, §5.4; RF-08, RF-15): o lote, os candidatos e a chamada 1.

O lote são os `head`s `pending` de um `event` (as `memory` novas N₁…Nₖ). Os candidatos C são os
`head`s consolidados sem `trigger` de nenhum `event` das Nᵢ: as irmãs do lote, que a retomada
deixa consolidadas, e os `head`s que um `merge` do lote ampliou não voltam a ser candidatos.
A chamada 1 só acontece se C não é vazio; a resposta traz, por Nᵢ, os `id`s de C relacionados.
Cada conferência que falha recusa só aquela Nᵢ (D-E3-8); nada é truncado nem corrigido.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from llm_memory.llm import LLMClient
from llm_memory.search import EmptyQueryError, SearchIndex
from llm_memory.storage.errors import StorageError
from llm_memory.storage.store import Store

MAX_CANDIDATES = 5

# D-E9-2: acima de `K_PER_NODE × 3` elegíveis a busca escolhe, por `memory` nova, os `K_PER_NODE`
# primeiros por bm25; até esse limiar a chamada 1 recebe todos, como na E8.
K_PER_NODE = 20
SEARCH_THRESHOLD = K_PER_NODE * 3

# Texto medido na 3.ª rodada da M3.1 (achado 16); não reescrever sem medir de novo.
SYSTEM_CALL_1 = """\
You maintain a long-term memory of facts about a user. Each memory is a short English sentence with the literal excerpts that justify it.
Below are NEW memories, just extracted from one event, and the titles of the EXISTING current memories.
For each new memory, list the existing memories about the same subject: the same fact, another value of it (older or newer), or something the new memory continues, details or depends on. Do not list memories that only share a broad topic.
Existing memories marked (same title) have exactly the title of a new memory.
List at most 5, most related first; an empty list when none is related."""  # noqa: E501

REFUSAL_NO_ENTRY = "call 1 returned no entry for this memory"
REFUSAL_REPEATED_ENTRY = "call 1 returned more than one entry for this memory"
REFUSAL_REPEATED_ID = "call 1 listed the same id more than once for this memory"
REFUSAL_TOO_MANY = f"call 1 listed more than {MAX_CANDIDATES} ids for this memory"


@dataclass(frozen=True)
class Node:
    """Uma `memory` (`head` ou das `depths`) como o modelo a vê: `id`, `title` e `excerpts`."""

    id: int
    title: str
    excerpts: tuple[str, ...]


@dataclass
class Usage:
    """Chamadas concluídas ao LLM e os *tokens* delas, somados ao longo de um `event`."""

    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


def ask(client: LLMClient, usage: Usage, system: str, message: str, schema: dict) -> dict:
    """Uma chamada ao LLM; só a que termina entra na conta (`LLMError` sobe sem ser registrada)."""
    reply = client.complete_json(
        system=system, messages=[{"role": "user", "content": message}], schema=schema
    )
    usage.calls += 1
    usage.input_tokens += reply.input_tokens
    usage.output_tokens += reply.output_tokens
    return reply.data


def load_node(store: Store, memory_id: int) -> Node:
    """`title` do `head` ou da `memory` e os `excerpts` de todos os `trigger`s (por `event`)."""
    head = store.get_head(memory_id)
    if head is not None:
        title = head.title
    else:
        memory = store.get_memory(memory_id)
        if memory is None:
            raise StorageError(f"{store.db.path}: {memory_id} is neither a head nor a memory")
        title = memory.title
    excerpts = tuple(e for trigger in store.triggers_of(memory_id) for e in trigger.excerpts)
    return Node(memory_id, title, excerpts)


def format_node(node: Node) -> str:
    """`[id] title` e, na linha de baixo, `excerpts: a | b` (formato medido na M3.1)."""
    return f"[{node.id}] {node.title}\n    excerpts: {' | '.join(node.excerpts)}"


def load_batch(store: Store, event_id: int) -> list[Node]:
    """As `memory` novas do `event`: os `head`s `pending`, por `id`."""
    return [load_node(store, memory_id) for memory_id in store.pending_heads_of(event_id)]


def find_candidates(store: Store, batch: Sequence[Node]) -> list[tuple[int, str]]:
    """C: `(id, title)` dos `head`s consolidados sem `trigger` de nenhum `event` do lote (RF-15).

    Com mais de `SEARCH_THRESHOLD` elegíveis, só os `K_PER_NODE` primeiros por bm25 para cada
    `memory` nova (§5.2) mais os de `title` igual ao de alguma delas; a ordem é por `id`.
    """
    events = sorted({trigger.event_id for node in batch for trigger in store.triggers_of(node.id)})
    eligible = store.consolidated_heads(without_events=events)
    if len(eligible) <= SEARCH_THRESHOLD:
        return eligible
    new_titles = {node.title for node in batch}
    chosen = {id_ for id_, title in eligible if title in new_titles}
    with SearchIndex(_documents(store, eligible)) as index:
        for node in batch:
            try:
                chosen.update(index.search(_query_of(node), K_PER_NODE))
            except EmptyQueryError:
                continue  # sem termo válido: nenhum resultado da busca, só os de `title` igual
    return [(id_, title) for id_, title in eligible if id_ in chosen]


def _query_of(node: Node) -> str:
    return " ".join((node.title, *node.excerpts))


def _documents(store: Store, heads: Sequence[tuple[int, str]]) -> list[tuple[int, str]]:
    """Documento de cada `head`: `title`, `description`s e `excerpts` dos seus `trigger`s."""
    triggers = store.head_triggers()
    documents = []
    for id_, title in heads:
        parts = [title]
        for trigger in triggers.get(id_, ()):
            parts.append(trigger.description)
            parts.extend(trigger.excerpts)
        documents.append((id_, "\n".join(parts)))
    return documents


def call_1_message(batch: Sequence[Node], candidates: Sequence[tuple[int, str]]) -> str:
    new_titles = {node.title for node in batch}
    existing = "\n".join(
        f"[{id_}] {title}" + (" (same title)" if title in new_titles else "")
        for id_, title in candidates
    )
    return (
        "NEW memories:\n"
        + "\n".join(format_node(node) for node in batch)
        + "\n\nEXISTING current memories:\n"
        + existing
        + "\n\nUse the numbers in brackets as ids."
    )


def call_1_schema(batch: Sequence[Node], candidates: Sequence[tuple[int, str]]) -> dict:
    """`enum` dos `id`s de Nᵢ em `memory` e dos de C em `related` (achado 14 da M5a)."""
    link = {
        "type": "object",
        "properties": {
            "memory": {"type": "string", "enum": [str(node.id) for node in batch]},
            "related": {
                "type": "array",
                "items": {"type": "string", "enum": [str(id_) for id_, _ in candidates]},
            },
        },
        "required": ["memory", "related"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"links": {"type": "array", "items": link}},
        "required": ["links"],
        "additionalProperties": False,
    }


def select_related(
    client: LLMClient,
    usage: Usage,
    batch: Sequence[Node],
    candidates: Sequence[tuple[int, str]],
) -> tuple[dict[int, tuple[int, ...]], dict[int, str]]:
    """Chamada 1: `(relacionados por Nᵢ, recusas por Nᵢ)`; a Nᵢ recusada não tem relacionados.

    Recusa a Nᵢ sem entrada, com entrada repetida, com `id` repetido na lista ou com mais de
    `MAX_CANDIDATES` `id`s. Lista vazia é válida (a Nᵢ vira `new_root`).
    """
    data = ask(
        client,
        usage,
        SYSTEM_CALL_1,
        call_1_message(batch, candidates),
        call_1_schema(batch, candidates),
    )
    entries: dict[int, list[list[int]]] = {}
    for link in data["links"]:
        entries.setdefault(int(link["memory"]), []).append([int(x) for x in link["related"]])
    related: dict[int, tuple[int, ...]] = {}
    refused: dict[int, str] = {}
    for node in batch:
        found = entries.get(node.id, [])
        if not found:
            refused[node.id] = REFUSAL_NO_ENTRY
        elif len(found) > 1:
            refused[node.id] = REFUSAL_REPEATED_ENTRY
        elif len(set(found[0])) != len(found[0]):
            refused[node.id] = REFUSAL_REPEATED_ID
        elif len(found[0]) > MAX_CANDIDATES:
            refused[node.id] = REFUSAL_TOO_MANY
        else:
            related[node.id] = tuple(found[0])
    return related, refused
