"""Ensaio de falha (PRD E1, §5.0, D-E1-18, M1.8): único lugar da matriz de quedas.

Cada operação de escrita que muda mais de uma linha (`create_head` e as três saídas da `surface`)
é uma transação (`BEGIN IMMEDIATE ... COMMIT`); uma falha no `hook("before_commit")` deve deixar o
banco **igual** ao de antes (dump de todas as tabelas) e o `check` sem problemas.

- Falha por exceção: roda em processo, na suíte rápida.
- Queda real (`slow`): um subprocesso (`sys.executable`) executa a operação e o `hook` chama
  `os._exit(1)` em `before_commit`. Duas formas: a queda comum, que deixa um `memory.db-journal`
  com o cabeçalho zerado (o SQLite não o trata como quente e a abertura para gravar o apaga,
  D-E1-14), e a queda com o diário sincronizado (o `hook` grava 3.000 linhas com o cache do SQLite
  minúsculo antes de cair), em que o `check` acusa `hot_journal` sem abrir o banco e a reabertura
  da `Store` faz o SQLite desfazer a transação.
"""

import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pytest

import llm_memory
from llm_memory.storage import Layout, Store, Trigger
from llm_memory.storage.check import check

OPERATIONS = ("create", "superseded", "isolated", "merged")
RECEIVED_AT = "2026-12-13T00:00:00Z"


class InjectedFailure(Exception):
    """Falha injetada pelo teste (nunca é uma exceção do SQLite)."""


def fail_at_commit(name: str) -> None:
    raise InjectedFailure(name)


@dataclass(frozen=True)
class Ids:
    leaving: int
    successor: int
    spare_event: int


@pytest.fixture
def case(tmp_path) -> tuple[Path, Ids]:
    """Pasta com dois `head`s (saindo e sucessor) e um `event` avulso, pronta para a queda."""
    home = tmp_path / "data"
    with Store.open(Layout(home)) as store:
        first = store.add_event("evento a", None, None, RECEIVED_AT)
        second = store.add_event("evento b", None, None, RECEIVED_AT)
        spare = store.add_event("evento avulso", None, None, RECEIVED_AT)
        leaving = store.create_head("Saindo", triggers=[Trigger(first, ("a",), "d", False)])
        successor = store.create_head("Sucessor", triggers=[Trigger(second, ("b",), "d", False)])
        # sem um `trigger`, o `check` acusaria `event_without_trigger` (M2.2.4)
        store.create_head("Avulso", triggers=[Trigger(spare, ("x",), "d", False)])
    assert check(home) == []
    return home, Ids(leaving, successor, spare)


def snapshot(home: Path) -> list[str]:
    """Dump de todas as tabelas (inclui `sqlite_sequence`, que guarda os `id`s já alocados)."""
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        return list(conn.iterdump())


def run_operation(home: Path, ids: Ids, operation: str, hook) -> None:
    with Store.open(Layout(home)) as store:
        if operation == "create":
            store.create_head(
                "Novo", triggers=[Trigger(ids.spare_event, ("n",), "d", False)], hook=hook
            )
            return
        isolated = operation == "isolated"
        store.exit_surface(
            ids.leaving,
            kind=operation,
            successor=None if isolated else ids.successor,
            linked_by=None if isolated else "ingestion",
            hook=hook,
        )


# ====================================================================== falha por exceção


@pytest.mark.parametrize("operation", OPERATIONS)
def test_a_failure_before_the_commit_leaves_the_database_as_it_was(case, operation):
    home, ids = case
    before = snapshot(home)

    with pytest.raises(InjectedFailure):
        run_operation(home, ids, operation, fail_at_commit)

    assert snapshot(home) == before
    assert not (home / "memory.db-journal").exists()
    assert check(home) == []


@pytest.mark.parametrize("operation", OPERATIONS)
def test_the_operation_works_after_a_failed_attempt(case, operation):
    home, ids = case
    before = snapshot(home)
    with pytest.raises(InjectedFailure):
        run_operation(home, ids, operation, fail_at_commit)

    run_operation(home, ids, operation, None)

    assert snapshot(home) != before
    assert check(home) == []


def test_a_failure_in_the_joint_write_leaves_the_database_as_it_was(case):
    home, _ = case
    before = snapshot(home)

    with Store.open(Layout(home)) as store, pytest.raises(InjectedFailure):
        store.add_event_with_heads(
            "Ana mora em Santos.",
            None,
            None,
            RECEIVED_AT,
            [("Ana lives in Santos.", "d", ["Ana mora"], False)],
            hook=fail_at_commit,
        )

    assert snapshot(home) == before
    assert not (home / "memory.db-journal").exists()
    assert check(home) == []


# ====================================================================== queda real (slow)

# O processo que cai: executa a operação e o `hook` chama `os._exit(1)` em `before_commit`. Com
# `spill`, o `hook` ainda grava muitas linhas com o cache do SQLite minúsculo, para o diário ser
# sincronizado (cabeçalho gravado) antes de a queda acontecer.
CRASH_SCRIPT = """
import os
import sys
from pathlib import Path

from llm_memory.storage import Layout, Store, Trigger

home, operation, leaving, successor, spare, spill = sys.argv[1:7]


def hook(name):
    if spill == "1":
        connection = store.db.conn
        connection.execute("PRAGMA cache_size=5")
        connection.executemany(
            "INSERT INTO events(text, received_at) VALUES (?, ?)",
            (("x" * 500, "2026-12-13T00:00:00Z") for _ in range(3000)),
        )
    print("crash:" + name, flush=True)
    os._exit(1)


store = Store.open(Layout(Path(home)))
if operation == "create":
    store.create_head("Novo", triggers=[Trigger(int(spare), ("n",), "d", False)], hook=hook)
else:
    isolated = operation == "isolated"
    store.exit_surface(
        int(leaving),
        kind=operation,
        successor=None if isolated else int(successor),
        linked_by=None if isolated else "ingestion",
        hook=hook,
    )
print("point not reached", flush=True)
sys.exit(3)
"""

# O processo que vem depois da queda: só reabre a `Store`.
REOPEN_SCRIPT = """
import sys
from pathlib import Path

from llm_memory.storage import Layout, Store

with Store.open(Layout(Path(sys.argv[1]))):
    pass
"""


def child_env(home: Path) -> dict[str, str]:
    """Ambiente da `.venv` do `uv` (o do próprio teste) com o pacote no `PYTHONPATH`."""
    source = str(Path(llm_memory.__file__).resolve().parents[1])
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [source, env.get("PYTHONPATH")]))
    env["LLM_MEMORY_HOME"] = str(home)
    return env


def run_python(home: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args],
        env=child_env(home),
        cwd=home.parent,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )


def crash_for_real(home: Path, ids: Ids, operation: str, *, spill: bool) -> None:
    """Executa a operação num subprocesso que cai (`os._exit(1)`) em `before_commit`."""
    process = run_python(
        home,
        "-c",
        CRASH_SCRIPT,
        str(home),
        operation,
        str(ids.leaving),
        str(ids.successor),
        str(ids.spare_event),
        "1" if spill else "0",
    )
    assert process.stdout == "crash:before_commit\n", (process.stdout, process.stderr)
    assert process.returncode == 1
    assert process.stderr == ""  # `os._exit(1)` sem traceback: não foi uma exceção


def reopen_in_new_process(home: Path) -> None:
    process = run_python(home, "-c", REOPEN_SCRIPT, str(home))
    assert process.returncode == 0, process.stderr


@pytest.mark.slow
@pytest.mark.parametrize("operation", OPERATIONS)
def test_a_real_crash_before_the_commit_leaves_nothing_after_reopening(case, operation):
    home, ids = case
    before = snapshot(home)
    crash_for_real(home, ids, operation, spill=False)

    reopen_in_new_process(home)

    assert not (home / "memory.db-journal").exists()  # D-E1-14: a abertura o apaga
    assert snapshot(home) == before
    assert check(home) == []


@pytest.mark.slow
@pytest.mark.parametrize("operation", OPERATIONS)
def test_a_truly_hot_journal_is_reported_by_check_and_undone_by_reopening_the_store(
    case, operation
):
    """Diário com o cabeçalho gravado (o SQLite o sincroniza antes do `COMMIT`): quente mesmo."""
    home, ids = case
    before = snapshot(home)
    crash_for_real(home, ids, operation, spill=True)
    assert (home / "memory.db-journal").read_bytes()[:8] != bytes(8)  # cabeçalho gravado: quente

    problems = check(home)

    assert [problem.code for problem in problems] == ["hot_journal"]

    reopen_in_new_process(home)

    assert not (home / "memory.db-journal").exists()  # o SQLite desfez a transação e o apagou
    assert snapshot(home) == before  # nem a operação nem os 3.000 `event`s ficaram
    assert check(home) == []
