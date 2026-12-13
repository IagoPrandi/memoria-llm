"""Fachada do armazenamento (PRD E1, §5.0): fina, sobre `Database` e `exit_surface`.

`Store` só abre para gravar (cria a pasta sob demanda, D-E0-4) e não roda nenhuma recuperação: toda
operação é uma transação, então uma queda não deixa estado a consertar. O `check` lê por conta
própria e nunca passa por aqui.
"""

from collections.abc import Sequence
from types import TracebackType
from typing import Self

from llm_memory.storage.db import Database, HeadRow, Hook, MemoryRow, Trigger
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
        memories: Sequence[tuple[str, Sequence[str]]],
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

    def get_head(self, memory_id: int) -> HeadRow | None:
        return self.db.get_head(memory_id)

    def heads_list(self) -> list[tuple[int, str]]:
        return self.db.heads_list()

    def ids_for_title(self, title: str) -> list[int]:
        return self.db.ids_for_title(title)

    def triggers_of(self, memory_id: int) -> list[Trigger]:
        return self.db.triggers_of(memory_id)

    def get_memory(self, memory_id: int) -> MemoryRow | None:
        return self.db.get_memory(memory_id)
