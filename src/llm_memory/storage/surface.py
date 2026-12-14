"""Saída da `surface` (PRD E1, §5.0; RF-19; D-E1-10; D-E1-16): uma transação por saída.

`exit_surface(db, leaving, kind=...)` tira o `head` `leaving` da `surface` de três modos:

- `superseded`: o sucessor passa a ter `previous = leaving` e fica consolidado;
- `isolated`: sem sucessor (a `memory` fica só no SQLite);
- `merged`: os `trigger`s de `leaving` passam para o sucessor.

Tudo roda em `BEGIN IMMEDIATE ... COMMIT`: o passo 0 (as pré-condições, que só leem; qualquer
recusa é `StorageError` e desfaz a transação sem gravar nada), a inserção de `leaving` em
`memories`, a cópia dos `trigger`s (`merged`), a atualização do sucessor (`superseded`) e a remoção
da linha de `leaving` em `heads`. Uma queda antes do `COMMIT` desfaz tudo; não há recuperação.
`hook("before_commit")` roda dentro da transação, antes do `COMMIT` (em produção é `None`).

*M3.2:* o corpo (`apply_exit`) roda numa transação já aberta, para `storage/outcomes.py` juntar a
saída e a linha de `decisions` numa só transação; `exit_surface` abre a transação e o chama.
"""

from llm_memory.storage.db import Database, Hook
from llm_memory.storage.errors import StorageError

KINDS = ("superseded", "isolated", "merged")
LINKED_BY_VALUES = ("ingestion", "periodic")


def exit_surface(
    db: Database,
    leaving: int,
    *,
    kind: str,
    successor: int | None = None,
    linked_by: str | None = None,
    hook: Hook | None = None,
) -> None:
    """Tira `leaving` da `surface` numa única transação (a fachada é `Store.exit_surface`)."""
    with db.transaction():
        apply_exit(db, leaving, kind=kind, successor=successor, linked_by=linked_by)
        if hook is not None:
            hook("before_commit")


def apply_exit(
    db: Database,
    leaving: int,
    *,
    kind: str,
    successor: int | None = None,
    linked_by: str | None = None,
) -> None:
    """Corpo de `exit_surface`: roda **dentro** de uma transação já aberta (quem chama a abre,
    chama o `hook` e fecha)."""
    previous_id, memory_linked_by, title = _check_preconditions(
        db, leaving, kind, successor, linked_by
    )
    if kind == "merged":
        # O `linked_by` da `memory` `merged` é o informado; `previous_id` ela não tem.
        memory_linked_by = linked_by
    db.conn.execute(
        "INSERT INTO memories (id, title, previous_id, isolated, merged_into, linked_by) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            leaving,
            title,
            previous_id,
            1 if kind == "isolated" else 0,
            successor if kind == "merged" else None,
            memory_linked_by,
        ),
    )
    if kind == "merged":
        db.conn.execute(
            "INSERT INTO triggers (event_id, memory_id, excerpts, description, paraphrase) "
            "SELECT event_id, ?, excerpts, description, paraphrase FROM triggers "
            "WHERE memory_id = ?",
            (successor, leaving),
        )
    elif kind == "superseded":
        db.conn.execute(
            "UPDATE heads SET previous_id = ?, linked_by = ?, consolidated = 1 WHERE id = ?",
            (leaving, linked_by, successor),
        )
    db.conn.execute("DELETE FROM heads WHERE id = ?", (leaving,))


def _check_preconditions(
    db: Database, leaving: int, kind: str, successor: int | None, linked_by: str | None
) -> tuple[int | None, str | None, str]:
    """Passo 0: só lê; qualquer recusa é `StorageError`. Devolve `previous_id`, `linked_by` e
    `title` do `head` que sai.

    Recusa o que o banco recusaria de qualquer modo, para a mensagem dizer a regra: `linked_by` em
    `isolated` (seria descartado), sucessor igual a `leaving`, `linked_by` fora de
    `ingestion`/`periodic`, `leaving` ou sucessor que não são `head`s ou que já estão em
    `memories`, `isolated` ou `merged` com `leaving` que tem `previous` (`CHECK` do esquema),
    `previous` de `leaving` que não está em `memories` (chave estrangeira), `superseded` com
    sucessor que já tem `previous` e `merged` com `event` em comum entre `leaving` e o sucessor.
    """

    def refuse(rule: str) -> StorageError:
        return StorageError(f"{db.path}: {rule}")

    if kind not in KINDS:
        raise refuse(f"unknown exit kind {kind!r}; expected one of {', '.join(KINDS)}")
    if kind == "isolated":
        if successor is not None:
            raise refuse("an isolated exit takes no successor")
        if linked_by is not None:
            raise refuse("an isolated exit takes no linked_by")
    else:
        if successor is None:
            raise refuse(f"a {kind} exit needs a successor")
        if linked_by is None:
            raise refuse(f"a {kind} exit needs linked_by")
        if linked_by not in LINKED_BY_VALUES:
            raise refuse(f"linked_by must be one of {', '.join(LINKED_BY_VALUES)}")
        if successor == leaving:
            raise refuse(f"head {leaving} cannot be its own successor")

    leaving_head = db.get_head(leaving)
    if leaving_head is None:
        raise refuse(f"the head that leaves (head {leaving}) is not in heads")
    if db.get_memory(leaving) is not None:
        raise refuse(f"head {leaving} is already in memories")
    if leaving_head.previous_id is not None:
        if kind in ("isolated", "merged"):
            raise refuse(f"a {kind} exit cannot leave head {leaving}: it has a previous")
        if db.get_memory(leaving_head.previous_id) is None:
            raise refuse(
                f"head {leaving} has previous {leaving_head.previous_id}, which is not in memories"
            )
    if successor is not None:
        successor_head = db.get_head(successor)
        if successor_head is None:
            raise refuse(f"the successor (head {successor}) is not in heads")
        if db.get_memory(successor) is not None:
            raise refuse(f"successor {successor} is already in memories")
        if kind == "superseded" and successor_head.previous_id is not None:
            raise refuse(f"successor {successor} already has a previous")
        if kind == "merged":
            shared = {t.event_id for t in db.triggers_of(leaving)} & {
                t.event_id for t in db.triggers_of(successor)
            }
            if shared:
                raise refuse(
                    f"head {leaving} shares events {sorted(shared)} with successor {successor}"
                )
    return leaving_head.previous_id, leaving_head.linked_by, leaving_head.title
