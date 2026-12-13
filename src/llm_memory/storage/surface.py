"""Saída da `surface` (PRD E1, §5.8; RF-19; D-E1-1, D-E1-10): quatro passos, com intenção gravada.

`exit_surface(leaving, kind=...)` tira o `head` `leaving` da `surface` de três modos:

- `superseded`: o sucessor passa a ter `previous = leaving` e fica consolidado;
- `isolated`: sem sucessor (a `memory` fica só no SQLite);
- `merged`: os `trigger`s de `leaving` passam para o sucessor, que ganha os `events` e o corpo.

| Passo | O que acontece |
|---|---|
| 0 | confere as pré-condições, sem gravar nada (recusa = `StorageError`) |
| 1 | numa transação: `leaving` em `memories` **e** a linha de `pending_exits` (`record_exit`) |
| 2 | `replace_head` do `.md` do sucessor (nada em `isolated`) |
| 3 | apaga o `.md` de `leaving` |
| 4 | apaga a linha de `pending_exits` |

Uma queda depois do passo 1 deixa a linha de `pending_exits`, e o `recovery` termina o trabalho
(princípio 2). Os pontos de `hook` (`before_commit`, `after_step_1`, `after_tmp`, `after_step_2`,
`after_step_3`, `after_step_4`) existem para os testes levantarem a falha; em produção é `None`.
O passo 2 é compartilhado com o `recovery` (`step_2_done`, `apply_step_2`).
"""

import dataclasses

from llm_memory.storage.db import Database, Hook, PendingExit
from llm_memory.storage.errors import StorageError
from llm_memory.storage.head_format import LINKED_BY_VALUES, Head
from llm_memory.storage.heads import HeadEntry, HeadStore

KINDS = ("superseded", "isolated", "merged")


def exit_surface(
    db: Database,
    heads: HeadStore,
    leaving: int,
    *,
    kind: str,
    successor: int | None = None,
    linked_by: str | None = None,
    hook: Hook | None = None,
) -> None:
    """Tira `leaving` da `surface` nos quatro passos da §5.8 (a fachada é `Store.exit_surface`)."""
    leaving_entry, leaving_head, successor_entry, successor_head = _check_preconditions(
        db, heads, leaving, kind, successor, linked_by
    )
    merged = kind == "merged"
    db.record_exit(
        leaving,
        kind=kind,
        title=leaving_head.title,
        leaving_file=leaving_entry.name,
        previous_id=leaving_head.previous,
        memory_linked_by=linked_by if merged else leaving_head.linked_by,
        successor_id=successor,
        successor_file=successor_entry.name if successor_entry else None,
        linked_by=linked_by,
        hook=hook,
    )
    _call(hook, "after_step_1")
    if successor_head is not None:
        pending = PendingExit(
            leaving, kind, leaving_entry.name, successor, successor_entry.name, linked_by
        )
        apply_step_2(heads, db, pending, successor_head, hook)
    _call(hook, "after_step_2")
    heads.delete_head(leaving)
    _call(hook, "after_step_3")
    db.delete_pending_exit(leaving)
    _call(hook, "after_step_4")


def step_2_done(db: Database, pending: PendingExit, successor: Head) -> bool:
    """Diz se o passo 2 já está no `.md` do sucessor (o `recovery` o refaz se não estiver).

    `superseded`: `previous == memory_id`. `merged`: `events` iguais aos `event_id`s de `triggers`
    do sucessor. `isolated` não tem passo 2. *M1.5:* um `previous` que não é nem ausente nem
    `memory_id` é `StorageError` (outra ligação ocupa o lugar; refazer o passo 2 a sobrescreveria).
    """
    if pending.kind == "isolated":
        return True
    if pending.kind == "superseded":
        if successor.previous is None:
            return False
        if successor.previous != pending.memory_id:
            raise StorageError(
                f"successor {pending.successor_id} already has previous {successor.previous}, "
                f"not {pending.memory_id}: a superseded exit cannot overwrite it"
            )
        return True
    return successor.events == _event_ids(db, pending.successor_id)


def apply_step_2(
    heads: HeadStore,
    db: Database,
    pending: PendingExit,
    successor: Head,
    hook: Hook | None = None,
) -> None:
    """Passo 2: `replace_head` do sucessor (pelo nome do arquivo); `isolated` não chama isto.

    `superseded`: `previous = memory_id`, `linked_by` da linha e `consolidated = True`.
    `merged`: `events` regerados de `triggers_of(sucessor)` (o resto do `Head` não muda).
    """
    if pending.kind == "superseded":
        updated = dataclasses.replace(
            successor, previous=pending.memory_id, linked_by=pending.linked_by, consolidated=True
        )
    else:
        updated = dataclasses.replace(successor, events=_event_ids(db, pending.successor_id))
    heads.replace_file(pending.successor_file, updated, hook=hook)


def _event_ids(db: Database, memory_id: int) -> tuple[int, ...]:
    return tuple(trigger.event_id for trigger in db.triggers_of(memory_id))


def _call(hook: Hook | None, name: str) -> None:
    if hook is not None:
        hook(name)


def _check_preconditions(
    db: Database,
    heads: HeadStore,
    leaving: int,
    kind: str,
    successor: int | None,
    linked_by: str | None,
) -> tuple[HeadEntry, Head, HeadEntry | None, Head | None]:
    """Passo 0 (§5.8): só lê; qualquer recusa é `StorageError` e nada muda no banco nem em `heads/`.

    Além da tabela da §5.8, recusa o que o banco recusaria de qualquer modo (*M1.5:*, para a recusa
    vir antes de qualquer gravação): `linked_by` em `isolated` (seria descartado), sucessor igual a
    `leaving`, `linked_by` fora de `ingestion`/`read`/`periodic`, `leaving` ou sucessor já em
    `memories`, `isolated` com `leaving` que tem `previous` (`CHECK` do esquema) e `previous` de
    `leaving` que não está em `memories` (chave estrangeira).
    """
    if kind not in KINDS:
        raise StorageError(f"unknown exit kind {kind!r}; expected one of {', '.join(KINDS)}")
    if kind == "isolated":
        if successor is not None:
            raise StorageError("an isolated exit takes no successor")
        if linked_by is not None:
            raise StorageError("an isolated exit takes no linked_by")
    else:
        if successor is None:
            raise StorageError(f"a {kind} exit needs a successor")
        if linked_by is None:
            raise StorageError(f"a {kind} exit needs linked_by")
        if linked_by not in LINKED_BY_VALUES:
            raise StorageError(f"linked_by must be one of {', '.join(LINKED_BY_VALUES)}")
        if successor == leaving:
            raise StorageError(f"head {leaving} cannot be its own successor")

    leaving_entry, leaving_head = _read_head(heads, leaving, "the head that leaves")
    if db.get_memory(leaving) is not None:
        raise StorageError(
            f"head {leaving} is already in memories: an exit is under way or the file is "
            "stale (recover first)"
        )
    if leaving_head.previous is not None:
        if kind == "isolated":
            raise StorageError(f"an isolated exit cannot leave head {leaving}: it has a previous")
        if kind == "merged":
            raise StorageError(f"a merged exit cannot leave head {leaving}: it has a previous")
        if db.get_memory(leaving_head.previous) is None:
            raise StorageError(
                f"head {leaving} has previous {leaving_head.previous}, which is not in memories"
            )
    if successor is None:
        return leaving_entry, leaving_head, None, None

    successor_entry, successor_head = _read_head(heads, successor, "the successor")
    if db.get_memory(successor) is not None:
        raise StorageError(f"successor {successor} is already in memories (stale file)")
    if kind == "superseded" and successor_head.previous is not None:
        raise StorageError(f"successor {successor} already has a previous")
    if kind == "merged":
        shared = {t.event_id for t in db.triggers_of(leaving)} & {
            t.event_id for t in db.triggers_of(successor)
        }
        if shared:
            raise StorageError(
                f"head {leaving} shares events {sorted(shared)} with successor {successor}"
            )
    return leaving_entry, leaving_head, successor_entry, successor_head


def _read_head(heads: HeadStore, memory_id: int, role: str) -> tuple[HeadEntry, Head]:
    """O `.md` de `memory_id` pelo índice (nome) e pelo disco (conteúdo); ausente é recusa."""
    entry = heads.index.get(memory_id)
    if entry is None:
        raise StorageError(f"{role} (head {memory_id}) has no file")
    file = heads.read_file(entry.name)
    if file is None:
        raise StorageError(f"{role} (head {memory_id}) has no file: {entry.name} is missing")
    if file.head.id != memory_id:
        raise StorageError(
            f"{entry.name}: the file has head id {file.head.id}, expected {memory_id}"
        )
    return entry, file.head
