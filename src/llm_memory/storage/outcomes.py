"""Aplicação dos cinco resultados da `consolidation` (PRD E3, §5.3; D-E3-2): sem LLM.

Cada operação é **uma** transação (`BEGIN IMMEDIATE ... COMMIT`) que confere as pré-condições,
aplica o efeito, grava a linha de `decisions` e chama `hook("before_commit")` antes do `COMMIT`:

- `record_merge(new, head)`: `new` sai como `merged` em `head`; `decisions`: `merge`, `head`.
- `record_supersede(new, head)`: `head` sai como `superseded` e `new` ganha `previous = head`;
  `decisions`: `supersede`, `head`.
- `record_branch(new, previous)`: `new` ganha `previous` (uma `memory` das `depths`) e fica
  consolidada; `decisions`: `branch`, `previous`.
- `record_late_event(new, older)`: `new` sai como `isolated`; `decisions`: `late_event`, `older`.
- `record_new_root(new)`: `new` fica consolidada, sem `previous`; `decisions`: `new_root`, nulo.

Pré-condições comuns (qualquer recusa é `StorageError` e nada é gravado): `new` é um `head`
`pending` (`consolidated = 0`) e sem `previous`; `new` ainda sem linha em `decisions`; `linked_by`
em `ingestion`/`periodic`; `model` e `decided_at` não vazios. `merge` e `supersede` pedem que o alvo
seja outro `head`, já consolidado; `branch` e `late_event`, que seja uma `memory` das `depths`
(em `memories`), nem `isolated` nem `merged`. As recusas de `exit_surface` continuam valendo.
As mensagens trazem só `id`s e a regra, nunca `title` nem texto de `event`.

`decided_at` vem de quem chama (como `received_at` em `add_event`): o `storage` não lê relógio.
"""

from llm_memory.storage.db import Database, Hook
from llm_memory.storage.errors import StorageError
from llm_memory.storage.surface import LINKED_BY_VALUES, apply_exit


def record_merge(
    db: Database,
    new: int,
    head: int,
    *,
    linked_by: str,
    model: str,
    decided_at: str,
    hook: Hook | None = None,
) -> None:
    """`new` já está contida em `head`: sai como `merged` (os `trigger`s passam para `head`)."""
    _record(db, "merge", new, head, linked_by, model, decided_at, hook)


def record_supersede(
    db: Database,
    new: int,
    head: int,
    *,
    linked_by: str,
    model: str,
    decided_at: str,
    hook: Hook | None = None,
) -> None:
    """`new` substitui `head`: `head` sai como `superseded` e `new` fica com `previous = head`."""
    _record(db, "supersede", new, head, linked_by, model, decided_at, hook)


def record_branch(
    db: Database,
    new: int,
    previous: int,
    *,
    linked_by: str,
    model: str,
    decided_at: str,
    hook: Hook | None = None,
) -> None:
    """`new` continua `previous` (uma `memory` das `depths`) sem tirar nada da `surface`."""
    _record(db, "branch", new, previous, linked_by, model, decided_at, hook)


def record_late_event(
    db: Database,
    new: int,
    older: int,
    *,
    linked_by: str,
    model: str,
    decided_at: str,
    hook: Hook | None = None,
) -> None:
    """`new` é um `event` tardio de `older` (uma `memory` das `depths`): sai como `isolated`.

    `older` só aparece em `decisions` (o esquema não guarda `linked_by` sem `previous`).
    """
    _record(db, "late_event", new, older, linked_by, model, decided_at, hook)


def record_new_root(
    db: Database,
    new: int,
    *,
    linked_by: str,
    model: str,
    decided_at: str,
    hook: Hook | None = None,
) -> None:
    """`new` começa uma árvore: fica consolidada, sem `previous`."""
    _record(db, "new_root", new, None, linked_by, model, decided_at, hook)


def _record(
    db: Database,
    outcome: str,
    new: int,
    target: int | None,
    linked_by: str,
    model: str,
    decided_at: str,
    hook: Hook | None,
) -> None:
    def refuse(rule: str) -> StorageError:
        return StorageError(f"{db.path}: {rule}")

    with db.transaction():
        if linked_by not in LINKED_BY_VALUES:
            raise refuse(f"linked_by must be one of {', '.join(LINKED_BY_VALUES)}")
        if not model.strip():
            raise refuse("model is empty")
        if not decided_at.strip():
            raise refuse("decided_at is empty")
        _check_new(db, new)
        if target is not None:
            if outcome in ("merge", "supersede"):
                _check_surface_target(db, outcome, target)
            else:
                _check_depths_target(db, outcome, target)
        if outcome == "merge":
            apply_exit(db, new, kind="merged", successor=target, linked_by=linked_by)
        elif outcome == "supersede":
            assert target is not None
            apply_exit(db, target, kind="superseded", successor=new, linked_by=linked_by)
        elif outcome == "branch":
            db.conn.execute(
                "UPDATE heads SET previous_id = ?, linked_by = ?, consolidated = 1 WHERE id = ?",
                (target, linked_by, new),
            )
        elif outcome == "late_event":
            apply_exit(db, new, kind="isolated")
        else:
            db.conn.execute("UPDATE heads SET consolidated = 1 WHERE id = ?", (new,))
        db.conn.execute(
            "INSERT INTO decisions (memory_id, outcome, target_id, linked_by, model, decided_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (new, outcome, target, linked_by, model, decided_at),
        )
        if hook is not None:
            hook("before_commit")


def _check_new(db: Database, new: int) -> None:
    """`new` é um `head` `pending`, sem `previous` e sem linha em `decisions`."""
    head = db.get_head(new)
    if head is None:
        raise StorageError(f"{db.path}: the new memory (head {new}) is not in heads")
    if head.consolidated:
        raise StorageError(f"{db.path}: head {new} is already consolidated")
    if head.previous_id is not None:
        raise StorageError(f"{db.path}: head {new} already has a previous")
    if db.get_decision(new) is not None:
        raise StorageError(f"{db.path}: head {new} already has a decision")


def _check_surface_target(db: Database, outcome: str, target: int) -> None:
    """`merge` e `supersede`: o alvo é outro `head`, já consolidado (candidatos da `surface`)."""
    head = db.get_head(target)
    if head is None:
        raise StorageError(f"{db.path}: the {outcome} target (head {target}) is not in heads")
    if not head.consolidated:
        raise StorageError(f"{db.path}: the {outcome} target (head {target}) is not consolidated")


def _check_depths_target(db: Database, outcome: str, target: int) -> None:
    """`branch` e `late_event`: o alvo é uma `memory` das `depths`, nem `isolated` nem `merged`."""

    def refuse(rule: str) -> StorageError:
        return StorageError(f"{db.path}: the {outcome} target (memory {target}) {rule}")

    if db.get_head(target) is not None:
        raise refuse("is a head, not a memory of the depths")
    memory = db.get_memory(target)
    if memory is None:
        raise refuse("is not in memories")
    if memory.isolated:
        raise refuse("is isolated")
    if memory.merged_into is not None:
        raise refuse("is merged")
