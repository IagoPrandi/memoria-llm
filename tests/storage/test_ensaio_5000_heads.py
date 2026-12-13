"""`check` e `recover()` com 5.000 `head`s sintéticos (PRD E1, M1.7.3).

Estado: 5.000 `head`s em `heads/` (os 10 primeiros com o mesmo `title`, `collides_with`; 1.000
deles com `previous` apontando para uma das 1.000 `memories` `superseded`), 6.000 `event`s e
`trigger`s. O estado é montado direto no SQLite e em arquivos (criar 5.000 `head`s pela API custaria
uma transação do SQLite e um `fsync` cada) e **precisa** passar no `check` sem nenhum problema.

Os tempos são só registrados (`pytest -m slow -s`), nunca assertados: dependem do antivírus (achado
11 do PRD: 73 a 92 s na primeira leitura logo depois de escrever 5.000 arquivos). Cada execução
começa por uma operação diferente, porque a primeira leitura depois de escrever é a lenta: a
parametrização `check` e `recover_full_scan` dá o tempo “logo depois de escrever” de cada uma; as
demais rodadas são “aquecidas”.
"""

import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path

import pytest

from llm_memory.storage import Layout, Store, Trigger
from llm_memory.storage.check import check
from llm_memory.storage.filenames import file_name, file_name_with_id
from llm_memory.storage.head_format import Head, render

TOTAL_HEADS = 5000
TOTAL_DEPTHS = 1000
FIRST_HEAD = TOTAL_DEPTHS + 1  # ids 1..1000: `memories`; 1001..6000: `head`s
EXCERPTS = ("excerpt one", "excerpt two")
RECEIVED_AT = "2026-12-13T00:00:00Z"


class Crash(Exception):
    """Queda injetada pelo teste."""


def build(home: Path, *, heads: int = TOTAL_HEADS, depths: int = TOTAL_DEPTHS) -> dict[int, str]:
    """Monta o estado de `heads` `head`s e `depths` `memories`; devolve `id -> nome do arquivo`."""
    layout = Layout(home)
    Store.open(layout).close()  # cria o esquema v1 e as pastas
    last_id = depths + heads
    excerpts = json.dumps(list(EXCERPTS), ensure_ascii=False)
    names: dict[int, str] = {}
    taken: set[str] = set()
    with closing(sqlite3.connect(layout.db_path, isolation_level=None)) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("BEGIN IMMEDIATE")
        conn.executemany(
            "INSERT INTO memory_ids(id) VALUES (?)", ((i,) for i in range(1, last_id + 1))
        )
        conn.executemany(
            "INSERT INTO events(id, text, received_at) VALUES (?, ?, ?)",
            ((i, f"synthetic event {i}", RECEIVED_AT) for i in range(1, last_id + 1)),
        )
        conn.executemany(
            "INSERT INTO memories(id, title, previous_id, isolated, merged_into, linked_by) "
            "VALUES (?, ?, NULL, 0, NULL, NULL)",
            ((i, f"Depth {i} was superseded.") for i in range(1, depths + 1)),
        )
        conn.executemany(
            "INSERT INTO triggers(event_id, memory_id, excerpts) VALUES (?, ?, ?)",
            ((i, i, excerpts) for i in range(1, last_id + 1)),
        )
        conn.execute("COMMIT")
    for position in range(heads):
        memory_id = depths + 1 + position
        kept = position if position >= 10 else 0  # os 10 primeiros repetem o `title` (collision)
        title = f"Person {kept} works in City {kept % 97}."
        name = file_name(title)
        if name in taken:
            name = file_name_with_id(title, memory_id)
        taken.add(name)
        names[memory_id] = name
        depth = memory_id - depths
        has_previous = depth <= depths
        head = Head(
            memory_id,
            title,
            depth if has_previous else None,
            "ingestion" if has_previous else None,
            depths + 1 if 0 < position < 10 else None,
            (memory_id,),
            has_previous,
        )
        text = render(head, [Trigger(memory_id, EXCERPTS)])
        (layout.heads_dir / name).write_bytes(text.encode("utf-8"))
    return names


def timed(action):
    started = time.perf_counter()
    result = action()
    return result, time.perf_counter() - started


@pytest.mark.slow
@pytest.mark.parametrize("first", ["check", "recover_full_scan"])
def test_check_and_recover_with_5000_heads_end_without_problems_and_the_times_are_recorded(
    first, tmp_path
):
    home = tmp_path / "data"
    names, build_seconds = timed(lambda: build(home))
    assert len(names) == TOTAL_HEADS
    layout = Layout(home)
    times: dict[str, float] = {"write the 5000 heads and the database": build_seconds}

    def run_check(label: str) -> None:
        problems, times[label] = timed(lambda: check(home))
        assert problems == []

    def run_recover(label: str, *, full_scan: bool) -> None:
        with Store.open(layout) as store:  # a abertura já roda o `recover()` guiado, sem varredura
            assert store.recovery_report.did_nothing
            report, times[label] = timed(lambda: store.recover(full_scan=full_scan))
        assert report.did_nothing

    if first == "check":
        run_check("check, just after writing")
        run_recover("recover(full_scan=True), warm", full_scan=True)
    else:
        run_recover("recover(full_scan=True), just after writing", full_scan=True)
        run_check("check, warm")
    run_recover("recover(), guided, no scan", full_scan=False)
    if first == "check":
        run_check("check, warm")
        run_recover("recover(full_scan=True), warm (second)", full_scan=True)
    else:
        run_check("check, warm (second)")
        run_recover("recover(full_scan=True), warm (second)", full_scan=True)

    # com trabalho a fazer: uma queda de `superseded` entre dois `head`s no meio dos 5.000
    leaving, successor = FIRST_HEAD + 2000, FIRST_HEAD + 2001
    leaving_path = layout.heads_dir / names[leaving]
    leaving_bytes = leaving_path.read_bytes()

    def crash(name: str) -> None:
        if name == "after_step_1":
            raise Crash(name)

    with Store.open(layout) as store, pytest.raises(Crash):
        store.exit_surface(
            leaving, kind="superseded", successor=successor, linked_by="read", hook=crash
        )  # o primeiro uso do índice monta os 5.000 `head`s (varredura)
    problems, times["check, after the crash"] = timed(lambda: check(home))
    assert [problem.code for problem in problems] == [
        "head_in_depths",
        "lost_chain",
        "pending_exit",
    ]
    with Store.open(layout) as store:  # a abertura já fez o `recover()`; o relatório diz o que fez
        assert store.recovery_report.exits_closed == (leaving,)
        assert store.recovery_report.successors_updated == (leaving,)
        assert store.recovery_report.leaving_files_deleted == (leaving,)
    assert not leaving_path.exists()
    assert check(home) == []

    # o `.md` apagado que reaparece (queda de energia, achado 13): só a varredura completa o acha
    leaving_path.write_bytes(leaving_bytes)
    assert [problem.code for problem in check(home)] == ["head_in_depths"]
    with Store.open(layout) as store:
        guided, times["recover(), guided, with a stale .md"] = timed(store.recover)
        assert guided.did_nothing  # sem varredura, o `.md` velho passa
        assert [problem.code for problem in check(home)] == ["head_in_depths"]
        scanned, times["recover(full_scan=True), with a stale .md"] = timed(
            lambda: store.recover(full_scan=True)
        )
        assert scanned.stale_files_deleted == (leaving,)
    assert check(home) == []

    print(f"\nM1.7.3 (5.000 heads, primeira operacao: {first}):")
    for label, seconds in times.items():
        print(f"  {seconds:8.3f} s  {label}")


def test_the_builder_makes_a_state_that_check_accepts_in_small(tmp_path):
    """O construtor do estado, com poucos `head`s (rápido): nenhum problema e os nomes certos."""
    home = tmp_path / "data"

    names = build(home, heads=30, depths=12)

    assert len(names) == 30
    assert check(home) == []
    assert sum(1 for name in names.values() if "(" in name) == 9  # os 9 `title`s repetidos
