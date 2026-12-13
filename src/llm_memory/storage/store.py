"""Fachada do armazenamento (PRD E1, §5.1): abre o banco e passa a ponte entre `db` e `heads`.

`Store` só abre para gravar (cria a pasta e `heads/` sob demanda, D-E0-4); o `check` lê por conta
própria e nunca passa por aqui. `Store.open` roda o `recovery` antes de qualquer uso (§5.8: "quando
um comando abre o armazenamento para gravar") e guarda o relatório em `recovery_report`; a saída da
`surface` (`exit_surface`) e o `recovery` (`recover`) estão expostos aqui.
"""

from collections.abc import Sequence
from types import TracebackType
from typing import Self

from llm_memory.storage.db import Database, Hook, Trigger
from llm_memory.storage.head_format import Head
from llm_memory.storage.heads import HeadFile, HeadIndex, HeadStore
from llm_memory.storage.layout import Layout
from llm_memory.storage.recovery import RecoveryReport
from llm_memory.storage.recovery import recover as run_recovery
from llm_memory.storage.surface import exit_surface as run_exit_surface


class Store:
    """`Store.open(layout)`; feche com `close()` ou `with`.

    `recovery_report` é o relatório do `recovery` que rodou na abertura (vazio se nada faltava).
    """

    def __init__(self, db: Database, heads: HeadStore):
        self.db = db
        self.heads = heads
        self.recovery_report = RecoveryReport()

    @classmethod
    def open(cls, layout: Layout) -> Self:
        """Abre para gravar e roda `recover()` (sem `full_scan`) antes de devolver a `Store`.

        O índice só é montado depois (na primeira consulta), então já reflete o disco recuperado.
        Erro do `recovery` fecha o banco e sobe.
        """
        db = Database.open(layout, write=True)
        store = cls(db, HeadStore(db, layout.heads_dir))
        try:
            store.recovery_report = store.recover()
        except BaseException:
            db.close()
            raise
        return store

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

    def exit_surface(
        self,
        leaving: int,
        *,
        kind: str,
        successor: int | None = None,
        linked_by: str | None = None,
        hook: Hook | None = None,
    ) -> None:
        """Tira o `head` `leaving` da `surface` (`superseded`, `isolated` ou `merged`, §5.8)."""
        run_exit_surface(
            self.db,
            self.heads,
            leaving,
            kind=kind,
            successor=successor,
            linked_by=linked_by,
            hook=hook,
        )

    def recover(self, *, full_scan: bool = False, hook: Hook | None = None) -> RecoveryReport:
        """Termina o que uma queda deixou registrado (§5.8); `full_scan` varre os `head`s."""
        return run_recovery(self.db, self.heads, full_scan=full_scan, hook=hook)

    def read_head(self, memory_id: int) -> Head:
        return self.heads.read_head(memory_id)

    def scan_heads(self) -> list[HeadFile]:
        return self.heads.scan_heads()
