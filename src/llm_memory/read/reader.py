"""Leitura da memória (PRD E4, §5.3): `list_heads`, `open_memory` e `open_event`.

Cada função recebe um `Store` aberto e devolve um `dict` pronto para JSON. Nada aqui grava, e
nada consolida: um `head` `pending` sai com `consolidated: false` (D-E1-19). Cada nó entrega só a
si e aos seus ponteiros, nunca sucessores nem o caminho até a raiz (D6, RF-26).
"""

from typing import Literal, NotRequired, TypedDict

from llm_memory.search import EmptyQueryError, SearchIndex, head_documents
from llm_memory.storage import Store

# D-E6-3: acima de `EVENT_FULL_LIMIT` caracteres o `event` sai cortado em volta dos `excerpts`.
EVENT_FULL_LIMIT = 20000
EVENT_WINDOW = 1000
_GAP = "[…]"
# D-E9-4: `search_heads` devolve `DEFAULT_SEARCH_LIMIT` entradas por padrão e no máximo
# `MAX_SEARCH_LIMIT`.
DEFAULT_SEARCH_LIMIT = 20
MAX_SEARCH_LIMIT = 50
PARAPHRASE_PREFIX = (
    "[paraphrase] "  # D-E8-15: abre a `description` de `trigger` marcado no `list_heads`
)


class ReadError(Exception):
    """A `memory` ou o `event` pedido não pode ser lido; a mensagem traz o `id` e o motivo."""


class HeadItem(TypedDict):
    id: int
    title: str


class HeadListItem(HeadItem):
    # `description`s por `event_id` (D-E8-4), com `[paraphrase] ` na marcada (D-E8-15); ausente sem
    # triggers
    triggers: NotRequired[list[str]]
    previous: NotRequired[int]  # só quando o `head` tem `previous`


class HeadList(TypedDict):
    heads: list[HeadListItem]


class TriggerView(TypedDict):
    event_id: int
    description: str
    paraphrase: bool
    excerpts: list[str]


class EventText(TypedDict):
    id: int
    date: str | None  # `occurred_at[:10]`
    text: str  # inteiro, ou cortado em volta dos `excerpts` quando `truncated`
    truncated: bool


class MemoryView(TypedDict):
    id: int
    title: str
    state: Literal["head", "depths"]
    consolidated: bool
    previous: int | None
    previous_title: NotRequired[str]  # só quando `previous` não é `null`
    triggers: list[TriggerView]
    events: list[EventText]


class EventView(TypedDict):
    id: int
    text: str
    occurred_at: str | None
    source: str | None
    siblings: list[HeadItem]


def _items(rows: list[tuple[int, str]]) -> list[HeadItem]:
    return [{"id": id_, "title": title} for id_, title in rows]


def _head_item(
    id_: int,
    title: str,
    previous: int | None,
    descriptions: list[tuple[str, bool]] | None,
) -> HeadListItem:
    """A entrada do `head` em `list_heads` e `search_heads`; `descriptions` `None` é o formato sem
    `triggers`."""
    head: HeadListItem = {"id": id_, "title": title}
    if descriptions is not None:
        head["triggers"] = [
            f"{PARAPHRASE_PREFIX}{description}" if paraphrase else description
            for description, paraphrase in descriptions
        ]
    if previous is not None:
        head["previous"] = previous
    return head


def list_heads(store: Store, *, with_triggers: bool = True) -> HeadList:
    """Todos os `head`s (`pending` incluídos), por `id`, cada um com as `description`s dos seus
    `trigger`s em ordem de `event_id` (D-E8-4), com o prefixo `[paraphrase] ` nas marcadas
    (D-E8-15); `with_triggers=False` devolve o formato sem elas.
    """
    descriptions = store.head_descriptions() if with_triggers else {}
    return {
        "heads": [
            _head_item(id_, title, previous, descriptions[id_] if with_triggers else None)
            for id_, title, previous in store.heads_with_previous()
        ]
    }


def search_heads(
    store: Store, query: str, limit: int = DEFAULT_SEARCH_LIMIT, *, with_triggers: bool = True
) -> HeadList:
    """Os `limit` `head`s que melhor casam com as palavras de `query`, por bm25 (D-E9-4), com as
    mesmas entradas do `list_heads`. O índice é montado a cada chamada (D-E9-1). `limit` fora de
    1 a `MAX_SEARCH_LIMIT` e consulta sem termo válido são `ReadError`.
    """
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ReadError("limit must be an integer")
    if not 1 <= limit <= MAX_SEARCH_LIMIT:
        raise ReadError(f"limit must be from 1 to {MAX_SEARCH_LIMIT}")
    heads = {id_: (title, previous) for id_, title, previous in store.heads_with_previous()}
    documents = head_documents(store, [(id_, title) for id_, (title, _) in heads.items()])
    try:
        with SearchIndex(documents) as index:
            found = index.search(query, limit)
    except EmptyQueryError as error:
        raise ReadError(
            "the query has no valid term: use words of 3 or more letters, other than "
            "common words such as 'the' or 'and'"
        ) from error
    descriptions = store.head_descriptions() if with_triggers else {}
    return {
        "heads": [
            _head_item(id_, *heads[id_], descriptions[id_] if with_triggers else None)
            for id_ in found
        ]
    }


def _cut(text: str, excerpts: tuple[str, ...], memory_id: int, event_id: int) -> str:
    """Os trechos de `text` a `EVENT_WINDOW` caracteres de cada lado de cada `excerpt`.

    Janelas que se sobrepõem ou se tocam viram uma só; os pedaços vão em ordem de posição, unidos
    por uma linha `[…]`, que também abre ou fecha o texto quando ele continua além do pedaço.
    """
    windows: list[tuple[int, int]] = []
    for excerpt in excerpts:
        start = text.find(excerpt)
        if start < 0:
            raise ReadError(f"excerpt of memory {memory_id} is not in the text of event {event_id}")
        windows.append(
            (max(0, start - EVENT_WINDOW), min(len(text), start + len(excerpt) + EVENT_WINDOW))
        )
    windows.sort()
    joined = [windows[0]]
    for start, end in windows[1:]:
        if start <= joined[-1][1]:
            joined[-1] = (joined[-1][0], max(joined[-1][1], end))
        else:
            joined.append((start, end))
    body = f"\n{_GAP}\n".join(text[start:end] for start, end in joined)
    head = f"{_GAP}\n" if joined[0][0] > 0 else ""
    tail = f"\n{_GAP}" if joined[-1][1] < len(text) else ""
    return head + body + tail


def _event_text(
    store: Store, memory_id: int, event_id: int, excerpts: tuple[str, ...]
) -> EventText:
    event = store.get_event(event_id)
    if event is None:
        raise ReadError(f"memory {memory_id} has a trigger from missing event {event_id}")
    date = event.occurred_at[:10] if event.occurred_at is not None else None
    if len(event.text) <= EVENT_FULL_LIMIT:
        return {"id": event_id, "date": date, "text": event.text, "truncated": False}
    text = _cut(event.text, excerpts, memory_id, event_id)
    return {"id": event_id, "date": date, "text": text, "truncated": True}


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
    triggers = store.triggers_of(memory_id)
    view: MemoryView = {
        "id": memory_id,
        "title": title,
        "state": state,
        "consolidated": consolidated,
        "previous": previous,
        "triggers": [
            {
                "event_id": t.event_id,
                "description": t.description,
                "paraphrase": t.paraphrase,
                "excerpts": list(t.excerpts),
            }
            for t in triggers
        ],
        "events": [_event_text(store, memory_id, t.event_id, t.excerpts) for t in triggers],
    }
    if previous is not None:
        older = store.get_memory(previous)
        if older is None:
            raise ReadError(f"memory {memory_id} has a previous {previous} that does not exist")
        view["previous_title"] = older.title
    return view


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
