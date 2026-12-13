"""Ensaio de falha (PRD E1, M1.7.1 e M1.7.2; objetivo O4): queda em cada ponto, `recover`, `check`.

Para `create_head` e para os três resultados de `exit_surface` (`superseded`, `isolated`,
`merged`), em cada ponto de queda da matriz da M1.5, sobre um estado rico (vários `head`s, cadeia
de `previous`, `collides_with`, `memories` `superseded`, `isolated` e `merged`):

1. `check` **antes** do `recover`, com os problemas esperados do estado intermediário (a lista
   inteira, na ordem dos `code`s da §5.9);
2. `recover()`, pela reabertura da `Store`;
3. `check` **depois**, sem nenhum problema, e o estado igual ao de uma execução sem queda (ou ao
   de antes da operação, quando a queda veio antes do `COMMIT`).

M1.7.1 injeta a queda por uma exceção no `hook` (na biblioteca). M1.7.2 a faz de verdade: um
subprocesso (`sys.executable`) executa a operação e o `hook` chama `os._exit(1)` no ponto; os
processos seguintes são `python -m llm_memory check`, a reabertura da `Store` e `check` de novo.
Textos de `title`, `event` e `excerpt` são sintéticos.

**Diário do SQLite (achado 23 da M1.7, corrigido por D-E1-14):** uma queda real em
`before_commit` deixa um `memory.db-journal` cujo cabeçalho ainda não foi gravado (o SQLite só o
grava ao sincronizar o diário, antes do `COMMIT`). O `check` o acusa (`hot_journal`, sem abrir o
banco), mas o SQLite não o considera quente e só o apaga na próxima transação de escrita. Por isso
`Database.open(write=True)` termina com uma transação mínima de escrita, e a reabertura da `Store`
apaga o diário: o `check` fica limpo, como nos demais pontos. O ponto `before_commit` da queda real
fica na seção final, que inclui o teste do diário quente de verdade (cabeçalho gravado, o que um
`COMMIT` interrompido ou uma transação grande deixa), que a reabertura também desfaz.
"""

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pytest

import llm_memory
from llm_memory.storage import Layout, Store, Trigger
from llm_memory.storage.check import CODES, Problem, check

RECEIVED_AT = "2026-12-13T00:00:00Z"
CREATE_POINTS = (
    "before_commit",
    "after_step_1",
    "after_tmp",
    "after_link",
    "after_step_2",
    "after_step_3",
)
EXIT_POINTS = (
    "before_commit",
    "after_step_1",
    "after_tmp",
    "after_step_2",
    "after_step_3",
    "after_step_4",
)
KINDS = ("superseded", "isolated", "merged")
TABLES = (
    "events",
    "memory_ids",
    "memories",
    "triggers",
    "pending_creates",
    "pending_exits",
    "sqlite_sequence",
)

# Os problemas do `check` entre a queda e o `recover` (§5.9), na ordem dos `code`s. Cada linha tem
# a razão: o que a queda deixou no disco.
EXPECTED_BEFORE: dict[tuple[str, str], tuple[str, ...]] = {
    # create_head: a queda antes do COMMIT desfaz tudo (exceção); depois do passo 1 o `trigger`
    # existe sem `.md` (orphan_trigger) e a linha de intenção pede o `recovery`.
    ("create", "before_commit"): (),
    ("create", "after_step_1"): ("orphan_trigger", "pending_create"),
    ("create", "after_tmp"): ("leftover_temp_file", "orphan_trigger", "pending_create"),
    ("create", "after_link"): ("leftover_temp_file", "pending_create"),
    ("create", "after_step_2"): ("pending_create",),
    ("create", "after_step_3"): (),
    # superseded: depois do passo 1 o `head` que sai está em `memories` e ainda tem `.md`
    # (head_in_depths) e nada o aponta como `previous` (lost_chain, o defeito do achado 17).
    ("superseded", "before_commit"): (),
    ("superseded", "after_step_1"): ("head_in_depths", "lost_chain", "pending_exit"),
    ("superseded", "after_tmp"): (
        "leftover_temp_file",
        "head_in_depths",
        "lost_chain",
        "pending_exit",
    ),
    ("superseded", "after_step_2"): ("head_in_depths", "pending_exit"),
    ("superseded", "after_step_3"): ("pending_exit",),
    ("superseded", "after_step_4"): (),
    # isolated: não tem passo 2 (nem after_tmp); não há ligação a perder.
    ("isolated", "before_commit"): (),
    ("isolated", "after_step_1"): ("head_in_depths", "pending_exit"),
    ("isolated", "after_step_2"): ("head_in_depths", "pending_exit"),
    ("isolated", "after_step_3"): ("pending_exit",),
    ("isolated", "after_step_4"): (),
    # merged: depois do passo 1 o `.md` do destino ainda não tem os `events` do `merge`.
    ("merged", "before_commit"): (),
    ("merged", "after_step_1"): ("head_in_depths", "head_events_mismatch", "pending_exit"),
    ("merged", "after_tmp"): (
        "leftover_temp_file",
        "head_in_depths",
        "head_events_mismatch",
        "pending_exit",
    ),
    ("merged", "after_step_2"): ("head_in_depths", "pending_exit"),
    ("merged", "after_step_3"): ("pending_exit",),
    ("merged", "after_step_4"): (),
}


class Crash(Exception):
    """Queda injetada pelo teste (M1.7.1)."""


def crash_at(point: str) -> Callable[[str], None]:
    def hook(name: str) -> None:
        if name == point:
            raise Crash(name)

    return hook


@dataclass(frozen=True)
class Ids:
    """Os `id`s do estado rico e da operação ensaiada."""

    chain_head: int  # c3: `head` com `previous` (saída `superseded` do ensaio)
    old: int  # `head` sem `previous` (saída `isolated` e `merged`)
    new: int  # sucessor
    spare_event: int  # `event` já gravado, sem `trigger`: o de `create_head`
    next_memory_id: int  # o `id` que `create_head` vai alocar

    def leaving(self, operation: str) -> int:
        return self.chain_head if operation == "superseded" else self.old


def make_event(store: Store, text: str = "sentinel event text") -> int:
    return store.add_event(text, None, None, RECEIVED_AT)


def make_head(store: Store, title: str, *excerpts: str, collides_with: int | None = None) -> int:
    texts = excerpts or ("sentinel excerpt text",)
    return store.create_head(
        title, triggers=[Trigger(make_event(store), texts)], collides_with=collides_with
    )


def build_template(home: Path) -> Ids:
    """Estado rico montado só com a API, sem problemas, pronto para a operação ensaiada."""
    with Store.open(Layout(home)) as store:
        a = make_head(store, "Ana Lives In Santos", "sentinel excerpt a", "sentinel\nsecond line")
        make_head(store, "Ana Lives In Santos", collides_with=a)
        c1 = make_head(store, "Chain Old")
        c2 = make_head(store, "Chain Mid")
        store.exit_surface(c1, kind="superseded", successor=c2, linked_by="ingestion")
        c3 = make_head(store, "Chain New")
        store.exit_surface(c2, kind="superseded", successor=c3, linked_by="read")
        isolated = make_head(store, "Isolated Memory")
        store.exit_surface(isolated, kind="isolated")
        merged = make_head(store, "Merged Away")
        target = make_head(store, "Merge Target")
        store.exit_surface(merged, kind="merged", successor=target, linked_by="periodic")
        old = make_head(store, "Op Old")
        new = make_head(store, "Op New")
        spare = make_event(store)
    with closing(sqlite3.connect(home / "memory.db")) as conn:
        last = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'memory_ids'").fetchone()
    return Ids(c3, old, new, spare, last[0] + 1)


def run_operation(store: Store, ids: Ids, operation: str, hook: Callable[[str], None]) -> None:
    if operation == "create":
        store.create_head(
            "Op Head", triggers=[Trigger(ids.spare_event, ("sentinel excerpt",))], hook=hook
        )
        return
    isolated = operation == "isolated"
    store.exit_surface(
        ids.leaving(operation),
        kind=operation,
        successor=None if isolated else ids.new,
        linked_by=None if isolated else "read",
        hook=hook,
    )


def snapshot(home: Path) -> dict:
    """Todas as linhas das tabelas e os bytes de cada arquivo de `heads/` (para comparar estados).

    Só chamar sem `memory.db-journal` quente: a leitura de um banco com diário quente o desfaria.
    """
    with closing(sqlite3.connect(f"{(home / 'memory.db').as_uri()}?mode=ro", uri=True)) as conn:
        tables = {
            table: conn.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
            for table in TABLES
        }
    heads = {path.name: path.read_bytes() for path in sorted((home / "heads").iterdir())}
    return {"tables": tables, "heads": heads}


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    home = tmp_path_factory.mktemp("tpl") / "d"
    ids = build_template(home)
    assert check(home) == []  # o ponto de partida é um estado sem problemas
    return home, ids, snapshot(home)


@pytest.fixture(scope="module")
def completed(template, tmp_path_factory):
    """O estado de cada operação executada até o fim, sem queda (a referência do `recover`)."""
    template_home, ids, _ = template
    states = {}
    for operation in ("create", *KINDS):
        home = tmp_path_factory.mktemp("ref") / "d"
        copy_home(template_home, home)
        with Store.open(Layout(home)) as store:
            run_operation(store, ids, operation, lambda name: None)
        assert check(home) == []
        states[operation] = snapshot(home)
    return states


def copy_home(source: Path, target: Path) -> None:
    shutil.copytree(source, target)


@pytest.fixture
def case(template, tmp_path_factory):
    """Uma cópia nova do estado rico: `(home, ids, snapshot do estado de partida)`."""
    template_home, ids, before = template
    home = (
        tmp_path_factory.mktemp("c") / "d"
    )  # curto: `LLM_MEMORY_HOME` tem no máximo 120 caracteres
    copy_home(template_home, home)
    return home, ids, before


def points_for(operation: str, *, include_before_commit: bool) -> tuple[str, ...]:
    points = CREATE_POINTS if operation == "create" else EXIT_POINTS
    return tuple(
        point
        for point in points
        if (include_before_commit or point != "before_commit")
        and not (operation == "isolated" and point == "after_tmp")  # `isolated` não tem passo 2
    )


def matrix(*, include_before_commit: bool):
    for operation in ("create", *KINDS):
        for point in points_for(operation, include_before_commit=include_before_commit):
            yield pytest.param(operation, point, id=f"{operation}-{point}")


def needle_for(problem: Problem, operation: str, ids: Ids) -> str:
    """O `id` ou o nome que o `detail` de cada problema da queda tem de citar."""
    leaving = ids.leaving(operation)
    return {
        "pending_create": f"memory {ids.next_memory_id}",
        "orphan_trigger": f"memory {ids.next_memory_id}",
        "pending_exit": f"memory {leaving}",
        "lost_chain": f"memory {leaving}",
        "head_in_depths": f"head {leaving}",
        "head_events_mismatch": f"head {ids.new}",
        "leftover_temp_file": ".md.tmp",
    }[problem.code]


def assert_expected_problems(problems: list[Problem], expected: tuple[str, ...], operation, ids):
    assert tuple(problem.code for problem in problems) == expected
    for problem in problems:
        assert needle_for(problem, operation, ids) in problem.detail
        # §5.11: nenhum `detail` traz `title`, texto de `event` ou de `excerpt`
        assert "sentinel" not in problem.detail.lower()
        assert "Op " not in problem.detail and "Chain" not in problem.detail
    assert [problem.code for problem in problems] == sorted(
        (problem.code for problem in problems), key=CODES.index
    )


def assert_final_state(home: Path, point: str, operation: str, before: dict, completed: dict):
    """Depois do `recover`: o estado de uma execução sem queda (antes do `COMMIT`: o de antes)."""
    expected = before if point == "before_commit" else completed[operation]
    assert snapshot(home) == expected
    assert not list((home / "heads").glob("*.tmp"))


# ====================================================================== M1.7.1: biblioteca


@pytest.mark.parametrize(("operation", "point"), list(matrix(include_before_commit=True)))
def test_a_crash_by_exception_then_check_recover_check_ends_without_problems(
    operation, point, case, completed
):
    home, ids, before = case
    expected = EXPECTED_BEFORE[(operation, point)]
    store = Store.open(Layout(home))
    with pytest.raises(Crash):
        run_operation(store, ids, operation, crash_at(point))
    store.close()

    assert_expected_problems(check(home), expected, operation, ids)

    with Store.open(Layout(home)) as reopened:  # o `recover()` roda na abertura (§5.8)
        report = reopened.recovery_report
        assert report.did_nothing == (expected == ())
        assert reopened.recover().did_nothing  # o segundo `recover` não encontra mais nada

    assert check(home) == []
    assert_final_state(home, point, operation, before, completed)


@pytest.mark.parametrize(("operation", "point"), list(matrix(include_before_commit=True)))
def test_a_crash_by_exception_then_an_explicit_recover_ends_without_problems(
    operation, point, case, completed
):
    """Mesmo ensaio, com `Store.recover()` chamado de forma explícita na `Store` da queda."""
    home, ids, before = case
    store = Store.open(Layout(home))
    with pytest.raises(Crash):
        run_operation(store, ids, operation, crash_at(point))
    # a mesma conexão, depois da exceção, termina o trabalho registrado
    report = store.recover()
    store.close()

    assert report.did_nothing == (EXPECTED_BEFORE[(operation, point)] == ())
    assert check(home) == []
    assert_final_state(home, point, operation, before, completed)


def test_the_expected_matrix_covers_every_crash_point_of_the_four_operations():
    covered = {key for key in EXPECTED_BEFORE}
    wanted = {
        (operation, point)
        for operation in ("create", *KINDS)
        for point in points_for(operation, include_before_commit=True)
    }
    assert covered == wanted
    assert len(wanted) == 6 + 6 + 5 + 6  # create, superseded, isolated (sem after_tmp), merged
    assert all(set(codes) <= set(CODES) for codes in EXPECTED_BEFORE.values())


# ====================================================================== M1.7.2: queda real

# O processo que cai: executa a operação e o `hook` chama `os._exit(1)` no ponto. Com `spill`, o
# `hook` antes do `COMMIT` ainda grava muitas linhas com o cache do SQLite minúsculo, para o
# diário ser sincronizado (cabeçalho gravado) antes de a queda acontecer.
CRASH_SCRIPT = """
import os
import sys
from pathlib import Path

from llm_memory.storage import Layout, Store, Trigger

home, operation, point, target, successor, spill = sys.argv[1:7]


def hook(name):
    if name != point:
        return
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
    store.create_head("Op Head", triggers=[Trigger(int(target), ("sentinel excerpt",))], hook=hook)
else:
    isolated = operation == "isolated"
    store.exit_surface(
        int(target),
        kind=operation,
        successor=None if isolated else int(successor),
        linked_by=None if isolated else "read",
        hook=hook,
    )
print("point not reached", flush=True)
sys.exit(3)
"""

# O processo que vem depois da queda: reabre a `Store` (o `recover()` roda na abertura).
REOPEN_SCRIPT = """
import dataclasses
import json
import sys
from pathlib import Path

from llm_memory.storage import Layout, Store

with Store.open(Layout(Path(sys.argv[1]))) as store:
    print(json.dumps(dataclasses.asdict(store.recovery_report)))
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


def crash_for_real(
    home: Path, ids: Ids, operation: str, point: str, *, spill: bool = False
) -> subprocess.CompletedProcess:
    """Executa a operação num subprocesso que cai (`os._exit(1)`) no ponto; confere que caiu lá."""
    target = ids.spare_event if operation == "create" else ids.leaving(operation)
    process = run_python(
        home, "-c", CRASH_SCRIPT, str(home), operation, point, str(target), str(ids.new),
        "1" if spill else "0",
    )  # fmt: skip
    assert process.stdout == f"crash:{point}\n", (process.stdout, process.stderr)
    assert process.returncode == 1
    assert process.stderr == ""  # `os._exit(1)` sem traceback: não foi uma exceção
    return process


def cli_check(home: Path) -> tuple[int, list[str]]:
    """`python -m llm_memory check`: o código de saída e as linhas de `stdout`."""
    process = run_python(home, "-m", "llm_memory", "check")
    assert process.stderr == ""
    return process.returncode, process.stdout.splitlines()


def reopen_in_new_process(home: Path) -> dict:
    process = run_python(home, "-c", REOPEN_SCRIPT, str(home))
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


@pytest.mark.parametrize(("operation", "point"), list(matrix(include_before_commit=False)))
def test_a_real_process_crash_then_check_recover_check_ends_without_problems(
    operation, point, case, completed
):
    home, ids, before = case
    expected = EXPECTED_BEFORE[(operation, point)]
    crash_for_real(home, ids, operation, point)

    code, lines = cli_check(home)  # o processo seguinte: `llm-memory check`
    if expected:
        assert code == 3
        assert tuple(line.split(":", 1)[0] for line in lines) == expected
    else:
        assert (code, lines) == (0, ["check: no problems found"])
    assert_expected_problems(check(home), expected, operation, ids)  # e a biblioteca, em-processo

    report = reopen_in_new_process(home)  # `recover()` na abertura da `Store`, em outro processo
    assert (not any(report.values())) == (expected == ())

    assert cli_check(home) == (0, ["check: no problems found"])
    assert check(home) == []
    assert_final_state(home, point, operation, before, completed)


# ---------------------------------------------------------------------- o diário do SQLite


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def folder_listing(home: Path) -> list[str]:
    return sorted(str(path.relative_to(home)) for path in home.rglob("*"))


def assert_hot_journal_reported_without_opening_the_database(home: Path):
    """`check` acusa só `hot_journal` e não toca o banco nem o diário (hash, tamanho e lista)."""
    database, journal = home / "memory.db", home / "memory.db-journal"
    assert journal.is_file()
    state = (file_digest(database), file_digest(journal), folder_listing(home))
    mtimes = (database.stat().st_mtime_ns, journal.stat().st_mtime_ns)

    problems = check(home)

    assert [problem.code for problem in problems] == ["hot_journal"]
    assert "memory.db-journal" in problems[0].detail
    assert "the database was not opened" in problems[0].detail
    assert (file_digest(database), file_digest(journal), folder_listing(home)) == state
    assert (database.stat().st_mtime_ns, journal.stat().st_mtime_ns) == mtimes
    code, lines = cli_check(home)
    assert code == 3
    assert [line.split(":", 1)[0] for line in lines] == ["hot_journal"]
    assert (file_digest(database), file_digest(journal)) == state[:2]


ALL_OPERATIONS = ("create", *KINDS)


@pytest.mark.parametrize("operation", ALL_OPERATIONS)
def test_a_crash_inside_the_step_1_transaction_leaves_a_journal_that_check_reports_without_opening(
    operation, case
):
    home, ids, _ = case
    crash_for_real(home, ids, operation, "before_commit")

    assert_hot_journal_reported_without_opening_the_database(home)


@pytest.mark.parametrize("operation", ALL_OPERATIONS)
def test_after_the_crash_in_before_commit_the_reopening_leaves_the_database_as_it_was(
    operation, case
):
    """O banco está íntegro e a operação não aconteceu: sem `memories`, sem intenção, sem `.md`."""
    home, ids, before = case
    crash_for_real(home, ids, operation, "before_commit")

    report = reopen_in_new_process(home)

    assert not any(report.values())  # nada a refazer: a transação nunca foi confirmada
    assert snapshot(home) == before


@pytest.mark.parametrize("operation", ALL_OPERATIONS)
def test_after_the_crash_in_before_commit_the_reopening_leaves_check_without_problems(
    operation, case
):
    home, ids, _ = case
    crash_for_real(home, ids, operation, "before_commit")

    reopen_in_new_process(home)

    assert not (home / "memory.db-journal").exists()  # D-E1-14: a abertura o apaga
    assert check(home) == []


@pytest.mark.parametrize("operation", ALL_OPERATIONS)
def test_a_truly_hot_journal_is_reported_by_check_and_undone_by_reopening_the_store(
    operation, case
):
    """Diário com o cabeçalho gravado (o SQLite o sincroniza antes do `COMMIT`): quente de verdade.

    O `hook` em `before_commit` ainda grava 3.000 `event`s com o cache de 5 páginas, o que força o
    SQLite a derramar páginas e sincronizar o diário; depois `os._exit(1)` dentro da transação do
    passo 1. `check` acusa `hot_journal` sem abrir o banco; a reabertura da `Store` faz o SQLite
    desfazer a transação (o banco volta ao que era e o diário some) e `check` fica limpo.
    """
    home, ids, before = case
    crash_for_real(home, ids, operation, "before_commit", spill=True)
    assert (home / "memory.db-journal").read_bytes()[:8] != bytes(8)  # cabeçalho gravado: quente

    assert_hot_journal_reported_without_opening_the_database(home)

    report = reopen_in_new_process(home)

    assert not any(report.values())
    assert not (home / "memory.db-journal").exists()  # o SQLite desfez a transação e o apagou
    assert check(home) == []
    assert snapshot(home) == before  # nem a operação nem os 3.000 `event`s ficaram
