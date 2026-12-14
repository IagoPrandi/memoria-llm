"""Execução da `consolidation` (PRD E3, §5.6; RF-07, RF-13, RF-14): por `event`, em ordem.

`consolidate_event` junta os passos 1 a 3 e aplica o que foi aceito, uma transação por `memory`
(`record_*`). Recusa ou `LLMError`: as `memory` ficam `pending`, sem linha em `decisions`, e o
`event` pára de ser tratado (D-E3-8). `consolidate_pending` percorre os `event`s com `head`
`pending` por `id` crescente e pára no primeiro que teve recusa ou `LLMError` (princípio 4: a
ordem é preservada); a próxima `consolidation` decide de novo, já com o estado novo.

*M3.3:* quem captura o `LLMError` é `consolidate_event`, que é o único a saber quantas chamadas e
*tokens* já gastou; `consolidate_pending` só lê o resultado. Nenhuma outra exceção é capturada.
"""

from collections.abc import Callable
from dataclasses import dataclass

from llm_memory.consolidation.candidates import (
    Usage,
    find_candidates,
    load_batch,
    select_related,
)
from llm_memory.consolidation.context import build_trees
from llm_memory.consolidation.decide import OUTCOMES, Proposal, apply_in_order, decide
from llm_memory.ingestion.text import received_at_now
from llm_memory.llm import LLMClient, LLMError
from llm_memory.storage.errors import StorageError
from llm_memory.storage.store import Store


@dataclass(frozen=True)
class Refusal:
    """Uma `memory` que ficou `pending`: o `id` e a regra, nunca `title`, `excerpt` nem texto."""

    memory_id: int
    rule: str


@dataclass(frozen=True)
class EventResult:
    event_id: int
    outcomes: dict[str, int]  # aplicados, por `outcome` (os cinco, mesmo com zero)
    refusals: tuple[Refusal, ...]  # por `id` crescente
    llm_error: str | None  # mensagem do `LLMError` que interrompeu o `event`
    calls: int
    input_tokens: int
    output_tokens: int

    @property
    def stopped(self) -> bool:
        return bool(self.refusals) or self.llm_error is not None


@dataclass(frozen=True)
class PendingResult:
    """O acumulado de `consolidate_pending`: os `event`s tratados, o último pode ter parado."""

    events: tuple[EventResult, ...]

    @property
    def outcomes(self) -> dict[str, int]:
        return {o: sum(e.outcomes[o] for e in self.events) for o in OUTCOMES}

    @property
    def refusals(self) -> tuple[Refusal, ...]:
        return tuple(r for e in self.events for r in e.refusals)

    @property
    def calls(self) -> int:
        return sum(e.calls for e in self.events)

    @property
    def input_tokens(self) -> int:
        return sum(e.input_tokens for e in self.events)

    @property
    def output_tokens(self) -> int:
        return sum(e.output_tokens for e in self.events)

    @property
    def stopped_event(self) -> EventResult | None:
        """O `event` em que parou (recusa ou `LLMError`), ou `None` se tratou todos."""
        return self.events[-1] if self.events and self.events[-1].stopped else None


def consolidate_event(
    store: Store,
    client: LLMClient,
    event_id: int,
    *,
    linked_by: str,
    model: str,
    now: Callable[[], str] = received_at_now,
) -> EventResult:
    """Consolida o lote de `memory` `pending` do `event` (passos 1 a 3 e aplicação).

    Sem `memory` `pending` não há o que fazer (0 chamadas). Sem candidato, todas viram `new_root`
    sem chamar o LLM; sem nenhuma Nᵢ relacionada, só a chamada 1 acontece.
    """
    if store.get_event(event_id) is None:
        raise StorageError(f"{store.db.path}: event {event_id} does not exist")
    batch = load_batch(store, event_id)
    usage = Usage()
    if not batch:
        return _result(event_id, usage, dict.fromkeys(OUTCOMES, 0), {}, None)
    refused: dict[int, str] = {}
    try:
        candidates = find_candidates(store, batch)
        related: dict[int, tuple[int, ...]] = {}
        if candidates:
            related, refused = select_related(client, usage, batch, candidates)
        proposals = {
            node.id: Proposal(node.id, "new_root", None)
            for node in batch
            if node.id not in refused and not related.get(node.id)
        }
        trees = build_trees(store, batch, related)
        if trees:
            decided, rejected = decide(client, usage, trees)
            proposals.update(decided)
            refused.update(rejected)
    except LLMError as error:
        return _result(event_id, usage, dict.fromkeys(OUTCOMES, 0), {}, str(error))
    counts, refusals = apply_in_order(
        store, batch, proposals, refused, linked_by=linked_by, model=model, now=now
    )
    return _result(event_id, usage, counts, refusals, None)


def _result(
    event_id: int,
    usage: Usage,
    counts: dict[str, int],
    refusals: dict[int, str],
    llm_error: str | None,
) -> EventResult:
    return EventResult(
        event_id,
        counts,
        tuple(Refusal(memory_id, refusals[memory_id]) for memory_id in sorted(refusals)),
        llm_error,
        usage.calls,
        usage.input_tokens,
        usage.output_tokens,
    )


def consolidate_pending(
    store: Store,
    client: LLMClient,
    *,
    linked_by: str,
    model: str,
    now: Callable[[], str] = received_at_now,
) -> PendingResult:
    """Consolida os `event`s com `head` `pending`, por `id` crescente; pára no primeiro que teve
    recusa ou `LLMError`, devolvendo o acumulado (o `event` que parou é o último de `events`)."""
    events: list[EventResult] = []
    for event_id in store.pending_events():
        result = consolidate_event(
            store, client, event_id, linked_by=linked_by, model=model, now=now
        )
        events.append(result)
        if result.stopped:
            break
    return PendingResult(tuple(events))
