"""Passo 3 da `consolidation` (PRD E3, §5.5; RF-10, RF-11, RF-15): a chamada 2 e as cinco regras.

A chamada 2 devolve, por Nᵢ, um `outcome` e um `target`. O código confere (recusa = Nᵢ fica
`pending`, sem linha em `decisions`, D-E3-8):

1. `merge`/`supersede`: `target` é um `head` candidato mostrado a Nᵢ e ainda é `head`;
2. `branch`/`late_event`: `target` está nas `depths` de um caminho mostrado a Nᵢ (um `head` nunca
   é `previous`, D5);
3. `new_root` só com `target` vazio; os outros `outcome`s só com `target`;
4. dentro do lote, um mesmo H recebe no máximo um `merge` ou `supersede` (aplicação na ordem dos
   `id`s das Nᵢ);
5. a recusa do armazenamento (`StorageError`) também deixa Nᵢ `pending`.

*M3.3:* `isolated` e `merged` (parte da regra 2) não aparecem nas `depths` de um caminho (quem
sai como `isolated`/`merged` nunca é `previous`); se o estado ainda assim as trouxesse, o
armazenamento recusaria `branch`/`late_event` e a regra 5 deixaria Nᵢ `pending`.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from llm_memory.consolidation.candidates import Node, Usage, ask
from llm_memory.consolidation.context import Tree, call_2_message
from llm_memory.llm import LLMClient
from llm_memory.storage.errors import StorageError
from llm_memory.storage.store import Store

OUTCOMES = ("merge", "supersede", "branch", "late_event", "new_root")
MERGE_OR_SUPERSEDE = ("merge", "supersede")

# Texto medido na 3.ª rodada da M3.1 (achado 16); não reescrever sem medir de novo.
SYSTEM_CALL_2 = """\
You maintain a long-term memory of facts about a user as trees: each memory may point to the older memory it replaces or refines (its previous). CURRENT memories are the leaves; OLDER memories were replaced and are kept below.
For each NEW memory below you see the related trees: each CURRENT memory and its chain of OLDER memories down to the root, with the excerpts that justify each one.
Choose exactly one outcome per new memory:
- merge: the new memory states the same fact as a CURRENT memory (same or different wording, no new value). target = that CURRENT memory.
- supersede: the new memory gives a new value of the fact in a CURRENT memory, or refines it with a more specific state, so the CURRENT one is no longer the latest. target = that CURRENT memory.
- branch: the new memory is a different fact that continues or details an OLDER memory, without replacing anything. target = the most specific OLDER memory it continues. Never a CURRENT memory.
- A new memory that only adds a detail, a part, an example or a next step to a CURRENT memory that stays true is new_root, not supersede and not branch.
- late_event: the new memory repeats the fact of an OLDER memory (an old value reported late), not the current one. target = that OLDER memory.
- new_root: none of the above. target = "".
Only use ids shown for that new memory. Never supersede or merge on topic alone."""  # noqa: E501

REFUSAL_NO_DECISION = "call 2 returned no decision for this memory"
REFUSAL_REPEATED_DECISION = "call 2 returned more than one decision for this memory"
REFUSAL_RULE_1 = "rule 1: the {outcome} target {target} is not a head shown to this memory"
REFUSAL_RULE_1_GONE = "rule 1: the {outcome} target {target} is no longer a head"
REFUSAL_RULE_2 = "rule 2: the {outcome} target {target} is not in the depths shown to this memory"
REFUSAL_RULE_3_ROOT = "rule 3: new_root with a target"
REFUSAL_RULE_3_TARGET = "rule 3: {outcome} without a target"
REFUSAL_RULE_4 = "rule 4: head {target} already received a merge or a supersede in this batch"
REFUSAL_RULE_5 = "rule 5: the storage refused the {outcome}: {error}"


@dataclass(frozen=True)
class Proposal:
    """Um resultado conferido (regras 1 a 3), ainda por aplicar: `target` é `None` em `new_root`."""

    memory_id: int
    outcome: str
    target: int | None


def call_2_schema(trees: Sequence[Tree]) -> dict:
    """`enum` de `memory` (as Nᵢ com árvore), de `outcome` (os cinco) e de `target` (todos os `id`s
    mostrados a alguma Nᵢ, mais `""`)."""
    shown = sorted({memory_id for tree in trees for memory_id in tree.shown})
    decision = {
        "type": "object",
        "properties": {
            "memory": {"type": "string", "enum": [str(tree.new.id) for tree in trees]},
            "outcome": {"type": "string", "enum": list(OUTCOMES)},
            "target": {"type": "string", "enum": [str(memory_id) for memory_id in shown] + [""]},
        },
        "required": ["memory", "outcome", "target"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"decisions": {"type": "array", "items": decision}},
        "required": ["decisions"],
        "additionalProperties": False,
    }


def decide(
    client: LLMClient, usage: Usage, trees: Sequence[Tree]
) -> tuple[dict[int, Proposal], dict[int, str]]:
    """Chamada 2: `(propostas por Nᵢ, recusas por Nᵢ)`, conferidas pelas regras 1 a 3.

    A Nᵢ sem decisão, ou com mais de uma, é recusada; as regras 4 e 5 e a conferência de que o
    `head` ainda é `head` ficam para `apply_in_order`, que é quem vê o estado mudar no lote.
    """
    data = ask(client, usage, SYSTEM_CALL_2, call_2_message(trees), call_2_schema(trees))
    entries: dict[int, list[dict]] = {}
    for decision in data["decisions"]:
        entries.setdefault(int(decision["memory"]), []).append(decision)
    proposals: dict[int, Proposal] = {}
    refused: dict[int, str] = {}
    for tree in trees:
        found = entries.get(tree.new.id, [])
        if not found:
            refused[tree.new.id] = REFUSAL_NO_DECISION
        elif len(found) > 1:
            refused[tree.new.id] = REFUSAL_REPEATED_DECISION
        else:
            outcome = found[0]["outcome"]
            target = int(found[0]["target"]) if found[0]["target"] else None
            rule = _check(tree, outcome, target)
            if rule is None:
                proposals[tree.new.id] = Proposal(tree.new.id, outcome, target)
            else:
                refused[tree.new.id] = rule
    return proposals, refused


def _check(tree: Tree, outcome: str, target: int | None) -> str | None:
    """Regras 3, 1 e 2 (nessa ordem); `None` se a decisão é aceita, senão a regra que falhou."""
    if outcome == "new_root":
        return REFUSAL_RULE_3_ROOT if target is not None else None
    if target is None:
        return REFUSAL_RULE_3_TARGET.format(outcome=outcome)
    if outcome in MERGE_OR_SUPERSEDE:
        if target not in tree.heads:
            return REFUSAL_RULE_1.format(outcome=outcome, target=target)
    elif target not in tree.depths:
        return REFUSAL_RULE_2.format(outcome=outcome, target=target)
    return None


def apply_in_order(
    store: Store,
    batch: Sequence[Node],
    proposals: dict[int, Proposal],
    refused: dict[int, str],
    *,
    linked_by: str,
    model: str,
    now: Callable[[], str],
) -> tuple[dict[str, int], dict[int, str]]:
    """Aplica as propostas na ordem dos `id`s de N, cada uma numa transação (`record_*`).

    Devolve as contagens por `outcome` e as recusas (as recebidas mais as da aplicação: regra 4,
    `head` que deixou de ser `head` e regra 5). Uma Nᵢ recusada não impede as outras.
    """
    counts = dict.fromkeys(OUTCOMES, 0)
    refusals = dict(refused)
    taken: set[int] = set()  # os H que já receberam `merge` ou `supersede` neste lote
    for node in batch:
        proposal = proposals.get(node.id)
        if proposal is None:
            continue
        outcome, target = proposal.outcome, proposal.target
        if outcome in MERGE_OR_SUPERSEDE:
            assert target is not None
            if target in taken:
                refusals[node.id] = REFUSAL_RULE_4.format(target=target)
                continue
            if store.get_head(target) is None:
                refusals[node.id] = REFUSAL_RULE_1_GONE.format(outcome=outcome, target=target)
                continue
        try:
            _record(store, proposal, linked_by=linked_by, model=model, decided_at=now())
        except StorageError as error:
            refusals[node.id] = REFUSAL_RULE_5.format(outcome=outcome, error=error)
            continue
        counts[outcome] += 1
        if outcome in MERGE_OR_SUPERSEDE:
            assert target is not None
            taken.add(target)
    return counts, refusals


def _record(store: Store, proposal: Proposal, *, linked_by: str, model: str, decided_at: str):
    meta = {"linked_by": linked_by, "model": model, "decided_at": decided_at}
    if proposal.outcome == "new_root":
        store.record_new_root(proposal.memory_id, **meta)
        return
    operation = {
        "merge": store.record_merge,
        "supersede": store.record_supersede,
        "branch": store.record_branch,
        "late_event": store.record_late_event,
    }[proposal.outcome]
    assert proposal.target is not None
    operation(proposal.memory_id, proposal.target, **meta)
