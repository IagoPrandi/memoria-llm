"""`recovery` (PRD E1, §5.8; RF-19; D-E1-1, D-E1-9): termina o que uma queda deixou registrado.

Princípios 2 e 3: o `recovery` só termina o que está nas tabelas de intenção (`pending_creates` e
`pending_exits`) e **não varre** os `head`s: os nomes dos arquivos vêm das próprias linhas
(`pending_creates.title`, `pending_exits.leaving_file`/`successor_file`), e ele lê no máximo dois
`.md` por linha. Todo passo é refazível: rodar de novo, ou depois de uma queda no meio dele, chega
ao mesmo estado.

Ordem (§5.8): (a) apaga os `.md.tmp`; (b) cada linha de `pending_creates`, em ordem de
`memory_id`: refaz o passo 2 de `create_head` se o `.md` não está lá e apaga a linha; (c) cada
linha de `pending_exits`, em ordem de `memory_id`: refaz o passo 2 se faltar, apaga o `.md` de
`memory_id` (pelo `leaving_file`) se existir e apaga a linha. Com `full_scan=True`, ao fim, aplica a
regra do PRD mãe (§12.3): apaga todo `.md` cujo `id` já está em `memories` (varre a pasta).

Pontos de `hook` (só para os testes; em produção é `None`): `after_temp_cleanup`;
`after_create_step_2` e `after_create_step_3`; `after_exit_step_2`, `after_exit_step_3` e
`after_exit_step_4`; `after_stale_delete`; e os `after_tmp` e `after_link` do passo 2 refeito.
"""

from dataclasses import dataclass

from llm_memory.storage.db import Database, Hook, PendingExit
from llm_memory.storage.errors import StorageError
from llm_memory.storage.head_format import Head
from llm_memory.storage.heads import HeadStore
from llm_memory.storage.surface import apply_step_2, step_2_done


@dataclass(frozen=True)
class RecoveryReport:
    """O que o `recover` fez (para teste e para o log do comando); só contagens e `id`s.

    Nunca traz `title` nem texto de `event`. Os `id`s das saídas são os `memory_id` das linhas de
    `pending_exits`.
    """

    temp_files_deleted: int = 0
    heads_republished: tuple[int, ...] = ()
    creates_closed: tuple[int, ...] = ()
    successors_updated: tuple[int, ...] = ()
    leaving_files_deleted: tuple[int, ...] = ()
    exits_closed: tuple[int, ...] = ()
    stale_files_deleted: tuple[int, ...] = ()

    @property
    def did_nothing(self) -> bool:
        return self == RecoveryReport()


def recover(
    db: Database, heads: HeadStore, *, full_scan: bool = False, hook: Hook | None = None
) -> RecoveryReport:
    """Termina o trabalho registrado e devolve o relatório (a fachada é `Store.recover`)."""
    temp_files = heads.remove_temp_files()
    _call(hook, "after_temp_cleanup")

    republished: list[int] = []
    creates_closed: list[int] = []
    for create in db.pending_creates():
        if heads.finish_create(create, hook=hook):
            republished.append(create.memory_id)
        _call(hook, "after_create_step_2")
        db.delete_pending_create(create.memory_id)
        creates_closed.append(create.memory_id)
        _call(hook, "after_create_step_3")

    successors_updated: list[int] = []
    leaving_deleted: list[int] = []
    exits_closed: list[int] = []
    for exit_ in db.pending_exits():
        if _finish_step_2(db, heads, exit_, hook):
            successors_updated.append(exit_.memory_id)
        _call(hook, "after_exit_step_2")
        if _delete_leaving(heads, exit_):
            leaving_deleted.append(exit_.memory_id)
        _call(hook, "after_exit_step_3")
        db.delete_pending_exit(exit_.memory_id)
        exits_closed.append(exit_.memory_id)
        _call(hook, "after_exit_step_4")

    stale: list[int] = []
    if full_scan:
        for file in heads.scan_heads():
            if db.get_memory(file.head.id) is not None:
                heads.delete_file(file.name, file.head.id)
                stale.append(file.head.id)
                _call(hook, "after_stale_delete")

    return RecoveryReport(
        temp_files,
        tuple(republished),
        tuple(creates_closed),
        tuple(successors_updated),
        tuple(leaving_deleted),
        tuple(exits_closed),
        tuple(stale),
    )


def _call(hook: Hook | None, name: str) -> None:
    if hook is not None:
        hook(name)


def _finish_step_2(db: Database, heads: HeadStore, exit_: PendingExit, hook: Hook | None) -> bool:
    """Refaz o passo 2 da saída se faltar; `True` se refez. Lê só o `.md` do sucessor."""
    if exit_.kind == "isolated":
        return False
    file = heads.read_file(exit_.successor_file)
    if file is None:
        raise StorageError(
            f"exit of memory {exit_.memory_id}: successor file {exit_.successor_file} is missing"
        )
    _require_id(file.name, file.head, exit_.successor_id)
    if step_2_done(db, exit_, file.head):
        return False
    apply_step_2(heads, db, exit_, file.head, hook)
    return True


def _delete_leaving(heads: HeadStore, exit_: PendingExit) -> bool:
    """Apaga o `.md` de `memory_id` (pelo `leaving_file`) se existir; `True` se apagou.

    *M1.5:* um arquivo com esse nome mas com outro `id` é de outro `head` (o nome pode ter sido
    reaproveitado depois de o passo 3 ter ocorrido) e **não** é apagado.
    """
    file = heads.read_file(exit_.leaving_file)
    if file is None or file.head.id != exit_.memory_id:
        return False
    heads.delete_file(file.name, exit_.memory_id)
    return True


def _require_id(name: str, head: Head, expected: int | None) -> None:
    if head.id != expected:
        raise StorageError(f"{name}: the file has head id {head.id}, expected {expected}")
