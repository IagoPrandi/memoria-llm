"""Leitura da memória (PRD E4, §5.3): `list_heads`, `open_memory` e `open_event`.

Cada função recebe um `Store` aberto e devolve um `dict` pronto para JSON. Nada aqui grava, e
nada consolida: um `head` `pending` sai com `consolidated: false` (D-E1-19). Cada nó entrega só a
si e aos seus ponteiros, nunca sucessores nem o caminho até a raiz (D6, RF-26).
"""

from typing import Literal, TypedDict

from llm_memory.storage import Store


class ReadError(Exception):
    """A `memory` ou o `event` pedido não pode ser lido; a mensagem traz o `id` e o motivo."""


class HeadItem(TypedDict):
    id: int
    title: str


class HeadList(TypedDict):
    heads: list[HeadItem]


class TriggerView(TypedDict):
    event_id: int
    excerpts: list[str]


class MemoryView(TypedDict):
    id: int
    title: str
    state: Literal["head", "depths"]
    consolidated: bool
    previous: int | None
    triggers: list[TriggerView]


class EventView(TypedDict):
    id: int
    text: str
    occurred_at: str | None
    source: str | None
    siblings: list[HeadItem]


def _items(rows: list[tuple[int, str]]) -> list[HeadItem]:
    return [{"id": id_, "title": title} for id_, title in rows]


def list_heads(store: Store) -> HeadList:
    """Todos os `head`s (`pending` incluídos), por `id`."""
    return {"heads": _items(store.heads_list())}


def open_memory(store: Store, memory_id: int) -> MemoryView:
    """Uma `memory` legível (`head` ou das `depths`); o resto é `ReadError` com o motivo."""
    head = store.get_head(memory_id)
    if head is not None:
        title, previous, consolidated, state = (
            head.title,
            head.previous_id,
            head.consolidated,
            "head",
        )
    else:
        row = store.get_memory(memory_id)
        if row is None:
            raise ReadError(f"no memory with id {memory_id}")
        if row.isolated:
            raise ReadError(f"memory {memory_id} is isolated")
        if row.merged_into is not None:
            raise ReadError(f"memory {memory_id} was merged into {row.merged_into}")
        title, previous, consolidated, state = row.title, row.previous_id, True, "depths"
    return {
        "id": memory_id,
        "title": title,
        "state": state,
        "consolidated": consolidated,
        "previous": previous,
        "triggers": [
            {"event_id": t.event_id, "excerpts": list(t.excerpts)}
            for t in store.triggers_of(memory_id)
        ],
    }


def open_event(store: Store, event_id: int) -> EventView:
    """O `event` e as `memory` legíveis que ele motivou; `received_at` não sai (D10)."""
    event = store.get_event(event_id)
    if event is None:
        raise ReadError(f"no event with id {event_id}")
    return {
        "id": event.id,
        "text": event.text,
        "occurred_at": event.occurred_at,
        "source": event.source,
        "siblings": _items(store.readable_siblings(event_id)),
    }
