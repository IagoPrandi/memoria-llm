"""Fachada do armazenamento (PRD E1, §5.0): fina, sobre `Database`, `exit_surface` e `outcomes`.

`Store` só abre para gravar (cria a pasta sob demanda, D-E0-4) e não roda nenhuma recuperação: toda
operação é uma transação, então uma queda não deixa estado a consertar. O `check` lê por conta
própria e nunca passa por aqui.
"""

from collections.abc import Sequence
from types import TracebackType
from typing import Self

from llm_memory.storage import outcomes
from llm_memory.storage.db import (
    Database,
    Decision,
    Event,
    HeadRow,
    Hook,
    MemoryRow,
    Trigger,
)
from llm_memory.storage.layout import Layout
from llm_memory.storage.surface import exit_surface as run_exit_surface


class Store:
    """`Store.open(layout)`; feche com `close()` ou `with`."""

    def __init__(self, db: Database):
        self.db = db

    @classmethod
    def open(cls, layout: Layout) -> Self:
        """Abre para gravar (D-E1-14 incluída); depois de uma queda não há nada a consertar."""
        return cls(Database.open(layout, write=True))

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def add_event(
        self, text: str, occurred_at: str | None, source: str | None, received_at: str
    ) -> int:
        """Grava um `event` (imutável depois) e devolve o `id`."""
        return self.db.add_event(text, occurred_at, source, received_at)

    def create_head(
        self, title: str, *, triggers: Sequence[Trigger], hook: Hook | None = None
    ) -> int:
        """Cria um `head` com seus `trigger`s (D-E1-12: ao menos um) e devolve o `id`."""
        return self.db.create_head(title, triggers=triggers, hook=hook)

    def add_event_with_heads(
        self,
        text: str,
        occurred_at: str | None,
        source: str | None,
        received_at: str,
        memories: Sequence[tuple[str, str, Sequence[str], bool]],
        *,
        hook: Hook | None = None,
    ) -> tuple[int, list[int]]:
        """Grava o `event` e os `head`s das suas `memory` numa transação; `(event_id, ids)`."""
        return self.db.add_event_with_heads(
            text, occurred_at, source, received_at, memories, hook=hook
        )

    def exit_surface(
        self,
        leaving: int,
        *,
        kind: str,
        successor: int | None = None,
        linked_by: str | None = None,
        hook: Hook | None = None,
    ) -> None:
        """Tira o `head` `leaving` da `surface` (`superseded`, `isolated` ou `merged`)."""
        run_exit_surface(
            self.db, leaving, kind=kind, successor=successor, linked_by=linked_by, hook=hook
        )

    def record_merge(
        self,
        new: int,
        head: int,
        *,
        linked_by: str,
        model: str,
        decided_at: str,
        hook: Hook | None = None,
    ) -> None:
        """`merge`: `new` sai como `merged` em `head` e a `decision` é gravada (§5.3)."""
        outcomes.record_merge(
            self.db, new, head, linked_by=linked_by, model=model, decided_at=decided_at, hook=hook
        )

    def record_supersede(
        self,
        new: int,
        head: int,
        *,
        linked_by: str,
        model: str,
        decided_at: str,
        hook: Hook | None = None,
    ) -> None:
        """`supersede`: `head` sai como `superseded`, `new` ganha `previous` e a `decision`."""
        outcomes.record_supersede(
            self.db, new, head, linked_by=linked_by, model=model, decided_at=decided_at, hook=hook
        )

    def record_branch(
        self,
        new: int,
        previous: int,
        *,
        linked_by: str,
        model: str,
        decided_at: str,
        hook: Hook | None = None,
    ) -> None:
        """`branch` (`branch_from` do PRD): `new` ganha `previous` das `depths` e a `decision`."""
        outcomes.record_branch(
            self.db,
            new,
            previous,
            linked_by=linked_by,
            model=model,
            decided_at=decided_at,
            hook=hook,
        )

    def record_late_event(
        self,
        new: int,
        older: int,
        *,
        linked_by: str,
        model: str,
        decided_at: str,
        hook: Hook | None = None,
    ) -> None:
        """`late_event`: `new` sai como `isolated`; `older` fica só na `decision`."""
        outcomes.record_late_event(
            self.db, new, older, linked_by=linked_by, model=model, decided_at=decided_at, hook=hook
        )

    def record_new_root(
        self, new: int, *, linked_by: str, model: str, decided_at: str, hook: Hook | None = None
    ) -> None:
        """`new_root` (`mark_new_root` do PRD): `new` fica consolidada e a `decision` é gravada."""
        outcomes.record_new_root(
            self.db, new, linked_by=linked_by, model=model, decided_at=decided_at, hook=hook
        )

    def get_decision(self, memory_id: int) -> Decision | None:
        return self.db.get_decision(memory_id)

    def path_to_root(self, memory_id: int) -> list[int]:
        """`id`s de `memory_id` (`head` ou `memory`) até a raiz, começando por ele."""
        return self.db.path_to_root(memory_id)

    def get_head(self, memory_id: int) -> HeadRow | None:
        return self.db.get_head(memory_id)

    def heads_list(self) -> list[tuple[int, str]]:
        return self.db.heads_list()

    def heads_with_previous(self) -> list[tuple[int, str, int | None]]:
        """`(id, title, previous_id)` dos `head`s, por `id`: a base do `list_heads` (M6.3)."""
        return self.db.heads_with_previous()

    def head_descriptions(self) -> dict[int, list[tuple[str, bool]]]:
        """`(description, paraphrase)` dos `trigger`s de cada `head`, por `event_id`: a base do
        `list_heads`."""
        return self.db.head_descriptions()

    def readable_siblings(self, event_id: int) -> list[tuple[int, str]]:
        """`(id, title)` das `memory` legíveis com `trigger` do `event`, por `id`."""
        return self.db.readable_siblings(event_id)

    def ids_for_title(self, title: str) -> list[int]:
        return self.db.ids_for_title(title)

    def triggers_of(self, memory_id: int) -> list[Trigger]:
        return self.db.triggers_of(memory_id)

    def head_triggers(self) -> dict[int, list[Trigger]]:
        """`trigger`s de cada `head`, por `event_id`, numa só consulta (a base da busca)."""
        return self.db.head_triggers()

    def get_memory(self, memory_id: int) -> MemoryRow | None:
        return self.db.get_memory(memory_id)

    def get_event(self, event_id: int) -> Event | None:
        return self.db.get_event(event_id)

    def pending_events(self) -> list[int]:
        """`id`s dos `event`s com `head` `pending`, em ordem crescente."""
        return self.db.pending_events()

    def pending_heads_of(self, event_id: int) -> list[int]:
        """`id`s dos `head`s `pending` do `event`, por `id`: o lote da `consolidation`."""
        return self.db.pending_heads_of(event_id)

    def consolidated_heads(self, *, without_events: Sequence[int] = ()) -> list[tuple[int, str]]:
        """`(id, title)` dos `head`s consolidados sem `trigger` de `without_events` (candidatos)."""
        return self.db.consolidated_heads(without_events=without_events)
