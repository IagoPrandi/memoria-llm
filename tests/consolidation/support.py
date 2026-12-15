"""Montagem de estados e roteiros do `FakeClient` para os testes da `consolidation`."""

import json

from llm_memory.consolidation.run import EventResult
from llm_memory.storage import Store

LINKED_BY = "ingestion"
MODEL = "modelo-x"
DECIDED_AT = "2026-12-13T10:00:00Z"


def now() -> str:
    return DECIDED_AT


def add_event(store: Store, memories: list[tuple[str, str]]) -> tuple[int, list[int]]:
    """Um `event` com uma `memory` `pending` por `(title, excerpt)`."""
    text = ". ".join(excerpt for _, excerpt in memories)
    return store.add_event_with_heads(
        text,
        None,
        None,
        "2026-12-13T00:00:00Z",
        [(title, "d", [excerpt], False) for title, excerpt in memories],
    )


def root(store: Store, title: str, excerpt: str) -> int:
    """Um `head` consolidado sem `previous` (de um `event` próprio)."""
    _, (memory_id,) = add_event(store, [(title, excerpt)])
    store.record_new_root(memory_id, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT)
    return memory_id


def supersede(store: Store, old: int, title: str, excerpt: str) -> int:
    """Um `head` consolidado que substitui `old` (que passa às `depths`)."""
    _, (memory_id,) = add_event(store, [(title, excerpt)])
    store.record_supersede(memory_id, old, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT)
    return memory_id


def call_1(links: dict[int, list[int]]) -> dict:
    """Resposta da chamada 1: por Nᵢ, a lista de `id`s relacionados."""
    return {
        "links": [
            {"memory": str(memory), "related": [str(r) for r in related]}
            for memory, related in links.items()
        ]
    }


def call_2(*decisions: tuple[int, str, int | None]) -> dict:
    """Resposta da chamada 2: `(Nᵢ, outcome, target)`; `target` `None` vira `""`."""
    return {
        "decisions": [
            {
                "memory": str(memory),
                "outcome": outcome,
                "target": "" if target is None else str(target),
            }
            for memory, outcome, target in decisions
        ]
    }


def all_texts(store: Store) -> set[str]:
    """Todo `title` e `excerpt` gravados: nenhum pode aparecer numa recusa."""
    texts: set[str] = set()
    for table in ("heads", "memories"):
        texts.update(title for (title,) in store.db.conn.execute(f"SELECT title FROM {table}"))
    for (excerpts,) in store.db.conn.execute("SELECT excerpts FROM triggers"):
        texts.update(json.loads(excerpts))
    texts.update(text for (text,) in store.db.conn.execute("SELECT text FROM events"))
    return texts


def assert_stays_pending(store: Store, result: EventResult, memory_id: int, rule: str) -> None:
    """A `memory` ficou `pending` e sem `decision`; a recusa traz o `id` e a regra, sem texto."""
    head = store.get_head(memory_id)
    assert head is not None
    assert not head.consolidated
    assert store.get_decision(memory_id) is None
    matching = [r for r in result.refusals if r.memory_id == memory_id]
    assert len(matching) == 1
    assert rule in matching[0].rule
    for text in all_texts(store):
        assert text not in matching[0].rule
