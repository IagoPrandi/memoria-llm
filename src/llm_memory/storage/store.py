"""Fachada do armazenamento (PRD E1, §5.1): abre o banco e passa a ponte entre `db` e `heads`.

`Store` só abre para gravar (cria a pasta e `heads/` sob demanda, D-E0-4); o `check` lê por conta
própria e nunca passa por aqui. A saída da `surface` e o `recovery` (M1.5) entram nesta classe.
"""

from collections.abc import Sequence
from types import TracebackType
from typing import Self

from llm_memory.storage.db import Database, Hook, Trigger
from llm_memory.storage.head_format import Head
from llm_memory.storage.heads import HeadFile, HeadIndex, HeadStore
from llm_memory.storage.layout import Layout


class Store:
    """`Store.open(layout)`; feche com `close()` ou `with`."""

    def __init__(self, db: Database, heads: HeadStore):
        self.db = db
        self.heads = heads

    @classmethod
    def open(cls, layout: Layout) -> Self:
        db = Database.open(layout, write=True)
        return cls(db, HeadStore(db, layout.heads_dir))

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

    @property
    def index(self) -> HeadIndex:
        return self.heads.index

    def add_event(
        self, text: str, occurred_at: str | None, source: str | None, received_at: str
    ) -> int:
        """Grava um `event` (imutável depois) e devolve o `id`."""
        return self.db.add_event(text, occurred_at, source, received_at)

    def create_head(
        self,
        title: str,
        *,
        triggers: Sequence[Trigger],
        collides_with: int | None = None,
        hook: Hook | None = None,
    ) -> int:
        return self.heads.create_head(
            title, triggers=triggers, collides_with=collides_with, hook=hook
        )

    def replace_head(self, head: Head, *, hook: Hook | None = None) -> None:
        self.heads.replace_head(head, hook=hook)

    def delete_head(self, memory_id: int) -> None:
        self.heads.delete_head(memory_id)

    def read_head(self, memory_id: int) -> Head:
        return self.heads.read_head(memory_id)

    def scan_heads(self) -> list[HeadFile]:
        return self.heads.scan_heads()
