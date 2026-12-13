"""Saída da `surface` (PRD E1, §5.8, M1.5): quatro passos, pré-condições e queda em cada ponto.

Cada queda é simulada por um `hook` que levanta `Crash`; depois, `recover()` (ou a abertura de uma
`Store` nova, que o roda) tem de levar ao estado do fim normal, comparado por consulta direta ao
banco e à pasta (o `check` é da M1.6). O "fim normal" é o estado de uma execução idêntica sem queda.
"""

import dataclasses
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

from llm_memory.storage import Head, Layout, MemoryRow, PendingExit, StorageError, Store, Trigger
from llm_memory.storage.head_format import render_body
from llm_memory.storage.heads import HeadFile, scan_directory
from llm_memory.storage.surface import step_2_done

SENTINEL = "sentinel-text-must-not-appear-in-errors"
KINDS = ("superseded", "isolated", "merged")
POINTS = (
    "before_commit",
    "after_step_1",
    "after_tmp",
    "after_step_2",
    "after_step_3",
    "after_step_4",
)
# `isolated` não tem passo 2: não existe `after_tmp` (o `.md.tmp` é do `replace_head` do sucessor).
ISOLATED_POINTS = tuple(point for point in POINTS if point != "after_tmp")

windows_only = pytest.mark.skipif(
    sys.platform != "win32",
    reason="o Windows recusa trocar um arquivo aberto (achado 12)",
)


class Crash(Exception):
    """Queda injetada pelo teste (nunca é uma exceção do SQLite nem do sistema de arquivos)."""


OPENED: list[Store] = []


def open_store(layout: Layout) -> Store:
    """`Store.open` que o teste não precisa fechar: a fixture abaixo fecha no fim."""
    store = Store.open(layout)
    OPENED.append(store)
    return store


@pytest.fixture(autouse=True)
def close_opened_stores():
    yield
    while OPENED:
        OPENED.pop().close()


def crash_at(point: str):
    def hook(name: str) -> None:
        if name == point:
            raise Crash(name)

    return hook


def fail_if_called(name: str) -> None:
    raise AssertionError(f"the hook {name} must not run when step 0 refuses")


def new_event(store: Store) -> int:
    return store.add_event("e", None, None, "2026-12-13T00:00:00Z")


def make_head(
    store: Store,
    title: str,
    *,
    events: int = 1,
    excerpts: tuple[str, ...] = ("x",),
    collides_with: int | None = None,
) -> int:
    triggers = [Trigger(new_event(store), excerpts) for _ in range(events)]
    return store.create_head(title, triggers=triggers, collides_with=collides_with)


def disk_heads(heads_dir: Path) -> dict[int, HeadFile]:
    """O que está em `heads/`, lido do disco (sem índice), por `id`."""
    return {file.head.id: file for file in scan_directory(heads_dir)}


def file_names(heads_dir: Path) -> list[str]:
    return sorted(path.name for path in heads_dir.iterdir())


def snapshot(store: Store) -> dict:
    """Todas as linhas das seis tabelas e os bytes de cada arquivo de `heads/`."""
    tables = ("events", "memory_ids", "memories", "triggers", "pending_creates", "pending_exits")
    rows = {
        table: sorted(
            (tuple(row) for row in store.db.conn.execute(f"SELECT * FROM {table}")), key=repr
        )
        for table in tables
    }
    files = {path.name: path.read_bytes() for path in sorted(store.heads.heads_dir.iterdir())}
    return {"rows": rows, "files": files}


def assert_index_matches_disk(store: Store) -> None:
    """O índice em memória tem exatamente o que a pasta tem (`id`, nome, `previous`...)."""
    indexed = {(e.id, e.title, e.name, e.previous, e.events, e.consolidated) for e in store.index}
    on_disk = {
        (f.head.id, f.head.title, f.name, f.head.previous, f.head.events, f.head.consolidated)
        for f in scan_directory(store.heads.heads_dir)
    }
    assert indexed == on_disk


@dataclass
class Scenario:
    """Um armazenamento com o `head` que sai (`leaving`) e, se houver, o sucessor."""

    store: Store
    layout: Layout
    kind: str
    leaving: int
    successor: int | None
    linked_by: str | None

    def exit(self, hook=None) -> None:
        self.store.exit_surface(
            self.leaving,
            kind=self.kind,
            successor=self.successor,
            linked_by=self.linked_by,
            hook=hook,
        )


def build(kind: str, root: Path) -> Scenario:
    """`leaving` (id 1, event 1) e, para `superseded`/`merged`, o sucessor (id 2, events 2 e 3).

    No `merged` o sucessor já está consolidado, para provar que o passo 2 não mexe no resto.
    """
    layout = Layout(root)
    store = open_store(layout)
    leaving = make_head(store, "Old memory", excerpts=("old one", "old two"))
    if kind == "isolated":
        return Scenario(store, layout, kind, leaving, None, None)
    successor = make_head(
        store, "New memory", events=2, excerpts=("new one",), collides_with=leaving
    )
    if kind == "merged":
        consolidated = dataclasses.replace(store.read_head(successor), consolidated=True)
        store.replace_head(consolidated)
        return Scenario(store, layout, kind, leaving, successor, "read")
    return Scenario(store, layout, kind, leaving, successor, "ingestion")


def assert_normal_end(scenario: Scenario) -> None:
    """O estado do fim normal, por consulta direta: `memories`, `.md`s e `pending_exits`."""
    store, leaving, successor = scenario.store, scenario.leaving, scenario.successor
    disk = disk_heads(scenario.layout.heads_dir)
    assert leaving not in disk
    assert store.db.pending_exits() == []
    if scenario.kind == "isolated":
        assert store.db.get_memory(leaving) == MemoryRow(
            leaving, "Old memory", None, True, None, None
        )
        assert file_names(scenario.layout.heads_dir) == []
        return
    assert file_names(scenario.layout.heads_dir) == ["new-memory.md"]
    new = disk[successor]
    assert new.head.collides_with == leaving  # o resto do `Head` do sucessor não muda
    assert new.head.title == "New memory"
    if scenario.kind == "superseded":
        assert store.db.get_memory(leaving) == MemoryRow(
            leaving, "Old memory", None, False, None, None
        )
        assert (new.head.previous, new.head.linked_by) == (leaving, "ingestion")
        assert new.head.consolidated is True
        assert new.head.events == (2, 3)
        return
    assert store.db.get_memory(leaving) == MemoryRow(
        leaving, "Old memory", None, False, successor, "read"
    )
    triggers = store.db.triggers_of(successor)
    assert triggers == [
        Trigger(1, ("old one", "old two")),
        Trigger(2, ("new one",)),
        Trigger(3, ("new one",)),
    ]
    assert new.head.events == (1, 2, 3)
    assert new.body == render_body(triggers)
    assert "- old one\n- old two\n" in new.body
    assert (new.head.previous, new.head.linked_by) == (None, None)
    assert new.head.consolidated is True


def observed(scenario: Scenario) -> tuple[bool, int, bool, bool]:
    """(`leaving` em `memories`, linhas de `pending_exits`, `.md` de `leaving`, passo 2 feito)."""
    store, disk = scenario.store, disk_heads(scenario.layout.heads_dir)
    updated = False
    if scenario.kind == "superseded":
        updated = disk[scenario.successor].head.previous == scenario.leaving
    if scenario.kind == "merged":
        updated = scenario.leaving in disk[scenario.successor].head.events
    return (
        store.db.get_memory(scenario.leaving) is not None,
        len(store.db.pending_exits()),
        scenario.leaving in disk,
        updated,
    )


# O que a queda em cada ponto deixa no disco e no banco: (em `memories`, linhas de `pending_exits`,
# `.md` de `leaving` existe, passo 2 feito no sucessor).
LEFT_BY_THE_CRASH = {
    "before_commit": (False, 0, True, False),
    "after_step_1": (True, 1, True, False),
    "after_tmp": (True, 1, True, False),
    "after_step_2": (True, 1, True, True),
    "after_step_3": (True, 1, False, True),
    "after_step_4": (True, 0, False, True),
}


def check_crash_then_recover(kind: str, point: str, tmp_path: Path, *, reopen: bool) -> None:
    reference = build(kind, tmp_path / "reference")
    reference.exit()
    assert_normal_end(reference)
    normal_end = snapshot(reference.store)

    crashed = build(kind, tmp_path / "crashed")
    before = snapshot(crashed.store)
    with pytest.raises(Crash):
        crashed.exit(hook=crash_at(point))

    memory, pending, leaving_file, updated = LEFT_BY_THE_CRASH[point]
    assert observed(crashed) == (memory, pending, leaving_file, updated and kind != "isolated")
    if point == "after_tmp":
        assert any(name.endswith(".md.tmp") for name in file_names(crashed.layout.heads_dir))

    if reopen:
        crashed.store.close()
        crashed.store = open_store(crashed.layout)
        report = crashed.store.recovery_report
    else:
        report = crashed.store.recover()

    if point == "before_commit":  # nada aconteceu: o estado é o de antes
        assert snapshot(crashed.store) == before
        assert crashed.store.db.get_memory(crashed.leaving) is None
        assert crashed.leaving in disk_heads(crashed.layout.heads_dir)
        assert report.exits_closed == ()
    else:
        assert snapshot(crashed.store) == normal_end
        assert_normal_end(crashed)
        assert report.exits_closed == ((crashed.leaving,) if pending else ())
        redone = kind != "isolated" and point in ("after_step_1", "after_tmp")
        assert report.successors_updated == (
            (crashed.leaving,) if redone else ()
        )  # só o que faltava
        assert report.leaving_files_deleted == ((crashed.leaving,) if leaving_file else ())
    assert report.temp_files_deleted == (1 if point == "after_tmp" else 0)
    assert_index_matches_disk(crashed.store)
    assert crashed.store.recover().did_nothing  # e uma segunda vez não faz mais nada


# ------------------------------------------------- o fim normal, sem queda (passos 0 a 4)


@pytest.mark.parametrize("kind", KINDS)
def test_the_normal_end_has_memories_the_successor_updated_and_the_leaving_file_gone(
    kind, tmp_path
):
    scenario = build(kind, tmp_path / "dados")

    scenario.exit()

    assert_normal_end(scenario)
    assert_index_matches_disk(scenario.store)


@pytest.mark.parametrize("kind", KINDS)
def test_the_hook_points_run_in_order_and_each_leaves_the_state_of_its_step(kind, tmp_path):
    scenario = build(kind, tmp_path / "dados")
    calls: list[tuple[str, tuple]] = []

    def hook(name: str) -> None:
        calls.append((name, observed(scenario)))

    scenario.exit(hook=hook)

    points = ISOLATED_POINTS if kind == "isolated" else POINTS
    assert [name for name, _ in calls] == list(points)  # `isolated` não tem `after_tmp`
    for name, state in calls:
        memory, pending, leaving_file, updated = LEFT_BY_THE_CRASH[name]
        if name == "before_commit":  # dentro da transação: a mesma conexão já enxerga a linha
            assert state[2] is True
            continue
        assert state == (memory, pending, leaving_file, updated and kind != "isolated")


def test_the_store_facade_exits_the_surface(tmp_path):
    scenario = build("superseded", tmp_path / "dados")

    scenario.store.exit_surface(
        scenario.leaving, kind="superseded", successor=scenario.successor, linked_by="ingestion"
    )

    assert_normal_end(scenario)


def test_superseded_of_a_head_with_a_previous_keeps_the_previous_and_its_linked_by(tmp_path):
    layout = Layout(tmp_path / "dados")
    with Store.open(layout) as store:
        first = make_head(store, "First")
        second = make_head(store, "Second")
        third = make_head(store, "Third")
        store.exit_surface(first, kind="superseded", successor=second, linked_by="read")

        store.exit_surface(second, kind="superseded", successor=third, linked_by="periodic")

        assert store.db.get_memory(second) == MemoryRow(
            second, "Second", first, False, None, "read"
        )
        head = store.read_head(third)
        assert (head.previous, head.linked_by, head.consolidated) == (second, "periodic", True)
        assert file_names(layout.heads_dir) == ["third.md"]


def test_the_pending_row_carries_the_file_names_from_the_index_even_with_the_id_suffix(tmp_path):
    layout = Layout(tmp_path / "dados")
    with Store.open(layout) as store:
        make_head(store, "Old memory")
        leaving = make_head(store, "OLD MEMORY")  # mesmo nome: vira `old-memory (2).md`
        successor = make_head(store, "New memory")
        with pytest.raises(Crash):
            store.exit_surface(
                leaving,
                kind="merged",
                successor=successor,
                linked_by="periodic",
                hook=crash_at("after_step_1"),
            )

        assert store.db.pending_exits() == [
            PendingExit(
                leaving, "merged", "old-memory (2).md", successor, "new-memory.md", "periodic"
            )
        ]
        assert file_names(layout.heads_dir) == [
            "new-memory.md",
            "old-memory (2).md",
            "old-memory.md",
        ]

        store.recover()

        assert file_names(layout.heads_dir) == ["new-memory.md", "old-memory.md"]


# -------------------- queda em cada ponto, depois recover() (superseded, isolated, merged)


@pytest.mark.parametrize("point", POINTS)
def test_superseded_crash_then_recover_reaches_the_normal_end(point, tmp_path):
    check_crash_then_recover("superseded", point, tmp_path, reopen=False)


@pytest.mark.parametrize("point", ISOLATED_POINTS)
def test_isolated_crash_then_recover_reaches_the_normal_end(point, tmp_path):
    check_crash_then_recover("isolated", point, tmp_path, reopen=False)


@pytest.mark.parametrize("point", POINTS)
def test_merged_crash_then_recover_reaches_the_normal_end(point, tmp_path):
    check_crash_then_recover("merged", point, tmp_path, reopen=False)


@pytest.mark.parametrize(
    ("kind", "point"),
    [
        (kind, point)
        for kind in KINDS
        for point in (ISOLATED_POINTS if kind == "isolated" else POINTS)
    ],
)
def test_reopening_the_store_after_a_crash_reaches_the_normal_end(kind, point, tmp_path):
    check_crash_then_recover(kind, point, tmp_path, reopen=True)


def test_isolated_has_no_step_2_and_therefore_no_after_tmp_point(tmp_path):
    scenario = build("isolated", tmp_path / "dados")
    calls: list[str] = []

    scenario.exit(hook=calls.append)

    assert calls == [
        "before_commit",
        "after_step_1",
        "after_step_2",
        "after_step_3",
        "after_step_4",
    ]
    assert not any(name.endswith(".tmp") for name in file_names(scenario.layout.heads_dir))


@windows_only
@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_an_open_successor_file_blocks_step_2_and_the_recovery_finishes_after_it_is_closed(
    kind, tmp_path
):
    reference = build(kind, tmp_path / "reference")
    reference.exit()
    normal_end = snapshot(reference.store)
    blocked = build(kind, tmp_path / "blocked")

    with open(
        blocked.layout.heads_dir / "new-memory.md", "rb"
    ):  # outro leitor com o arquivo aberto
        with pytest.raises(StorageError, match="cannot replace the file"):
            blocked.exit()
        assert observed(blocked) == (True, 1, True, False)  # o erro sobe; nada é repetido

    blocked.store.recover()

    assert snapshot(blocked.store) == normal_end


# ---------------------------------------------------------- passo 0: as pré-condições


@pytest.fixture
def world(tmp_path):
    """Três `head`s (ids 1, 2 e 3, com os events 1, 2 e 3) numa `Store` aberta."""
    layout = Layout(tmp_path / "dados")
    with Store.open(layout) as store:
        for title in ("Alpha", "Bravo", "Charlie"):
            make_head(store, title, excerpts=(SENTINEL,))
        yield store


def assert_refused_and_nothing_changed(store: Store, match: str, **call) -> None:
    before = snapshot(store)

    with pytest.raises(StorageError, match=match) as raised:
        store.exit_surface(hook=fail_if_called, **call)

    assert SENTINEL not in str(raised.value)  # nunca repete o texto de `event` nem de `excerpt`
    assert snapshot(store) == before


def test_step_0_refuses_a_leaving_head_that_has_no_file(world):
    assert_refused_and_nothing_changed(
        world, "has no file", leaving=99, kind="superseded", successor=2, linked_by="read"
    )
    assert_refused_and_nothing_changed(world, "has no file", leaving=99, kind="isolated")


def test_step_0_refuses_a_leaving_file_removed_behind_the_back(world):
    assert world.index.get(1) is not None  # o índice (montado) ainda acha o nome
    (world.heads.heads_dir / "alpha.md").unlink()

    assert_refused_and_nothing_changed(world, "alpha.md is missing", leaving=1, kind="isolated")


def test_step_0_refuses_a_successor_that_has_no_file(world):
    assert_refused_and_nothing_changed(
        world, "successor", leaving=1, kind="superseded", successor=99, linked_by="read"
    )
    assert_refused_and_nothing_changed(
        world, "successor", leaving=1, kind="merged", successor=99, linked_by="read"
    )


def test_step_0_refuses_a_successor_file_removed_behind_the_back(world):
    assert world.index.get(2) is not None
    (world.heads.heads_dir / "bravo.md").unlink()

    assert_refused_and_nothing_changed(
        world, "bravo.md is missing", leaving=1, kind="superseded", successor=2, linked_by="read"
    )


def test_step_0_refuses_superseded_when_the_successor_already_has_a_previous(world):
    world.exit_surface(1, kind="superseded", successor=2, linked_by="read")

    assert_refused_and_nothing_changed(
        world, "already has a previous", leaving=3, kind="superseded", successor=2, linked_by="read"
    )


def test_step_0_refuses_isolated_with_a_successor(world):
    assert_refused_and_nothing_changed(
        world, "takes no successor", leaving=1, kind="isolated", successor=2
    )
    assert_refused_and_nothing_changed(
        world, "takes no successor", leaving=1, kind="isolated", successor=2, linked_by="read"
    )


def test_step_0_refuses_isolated_with_linked_by(world):
    assert_refused_and_nothing_changed(
        world, "takes no linked_by", leaving=1, kind="isolated", linked_by="read"
    )


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_step_0_refuses_superseded_and_merged_without_a_successor(kind, world):
    assert_refused_and_nothing_changed(
        world, "needs a successor", leaving=1, kind=kind, linked_by="read"
    )


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_step_0_refuses_superseded_and_merged_without_linked_by(kind, world):
    assert_refused_and_nothing_changed(world, "needs linked_by", leaving=1, kind=kind, successor=2)


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_step_0_refuses_a_linked_by_the_schema_does_not_know(kind, world):
    assert_refused_and_nothing_changed(
        world, "linked_by must be one of", leaving=1, kind=kind, successor=2, linked_by="whim"
    )


def test_step_0_refuses_an_unknown_kind(world):
    assert_refused_and_nothing_changed(world, "unknown exit kind", leaving=1, kind="vanished")


@pytest.mark.parametrize("kind", ["superseded", "merged"])
def test_step_0_refuses_a_head_that_would_be_its_own_successor(kind, world):
    assert_refused_and_nothing_changed(
        world, "its own successor", leaving=1, kind=kind, successor=1, linked_by="read"
    )


def test_step_0_refuses_merged_when_the_leaving_head_has_a_previous(world):
    world.exit_surface(1, kind="superseded", successor=2, linked_by="read")  # 2 tem `previous`

    assert_refused_and_nothing_changed(
        world, "has a previous", leaving=2, kind="merged", successor=3, linked_by="read"
    )


def test_step_0_refuses_isolated_when_the_leaving_head_has_a_previous(world):
    world.exit_surface(1, kind="superseded", successor=2, linked_by="read")

    assert_refused_and_nothing_changed(world, "has a previous", leaving=2, kind="isolated")


def test_step_0_refuses_superseded_when_the_previous_of_the_leaving_head_is_not_in_memories(world):
    broken = Head(
        2, "Bravo", 77, "read", None, (2,), False
    )  # `previous` que não está em `memories`
    world.replace_head(broken)

    assert_refused_and_nothing_changed(
        world, "not in memories", leaving=2, kind="superseded", successor=3, linked_by="read"
    )


def test_step_0_refuses_merged_when_leaving_and_successor_share_an_event(world):
    twin = world.create_head("Delta", triggers=[Trigger(1, ("y",))])  # o event 1 é de Alpha também

    assert twin == 4
    assert_refused_and_nothing_changed(
        world, "shares events", leaving=1, kind="merged", successor=twin, linked_by="read"
    )


def test_step_0_refuses_a_leaving_head_that_is_already_in_memories(world):
    with pytest.raises(Crash):
        world.exit_surface(1, kind="isolated", hook=crash_at("after_step_1"))

    # o `.md` continua na pasta (a queda foi depois do passo 1), mas a `memory` já saiu
    assert_refused_and_nothing_changed(world, "already in memories", leaving=1, kind="isolated")


def test_step_0_refuses_a_successor_that_is_already_in_memories(world):
    with pytest.raises(Crash):
        world.exit_surface(2, kind="isolated", hook=crash_at("after_step_1"))

    assert_refused_and_nothing_changed(
        world, "already in memories", leaving=1, kind="superseded", successor=2, linked_by="read"
    )


def test_a_refusal_at_step_0_keeps_the_database_and_the_files_byte_for_byte(world):
    before = snapshot(world)

    for kwargs in (
        {"leaving": 1, "kind": "isolated", "successor": 2},
        {"leaving": 1, "kind": "merged"},
        {"leaving": 99, "kind": "isolated"},
    ):
        with pytest.raises(StorageError):
            world.exit_surface(**kwargs)

    assert snapshot(world) == before
    assert world.db.pending_exits() == []
    assert world.db.get_memory(1) is None


def test_step_0_refuses_a_leaving_file_that_has_another_id_than_the_index_says(world):
    assert world.index.get(1) is not None
    heads_dir = world.heads.heads_dir
    (heads_dir / "alpha.md").write_bytes((heads_dir / "bravo.md").read_bytes())

    assert_refused_and_nothing_changed(
        world, "has head id 2, expected 1", leaving=1, kind="isolated"
    )


def test_step_0_refuses_a_successor_file_that_has_another_id_than_the_index_says(world):
    assert world.index.get(2) is not None
    heads_dir = world.heads.heads_dir
    (heads_dir / "bravo.md").write_bytes((heads_dir / "charlie.md").read_bytes())

    assert_refused_and_nothing_changed(
        world,
        "has head id 3, expected 2",
        leaving=1,
        kind="superseded",
        successor=2,
        linked_by="read",
    )


def test_an_isolated_exit_has_no_step_2_so_it_is_always_done(world):
    pending = PendingExit(1, "isolated", "alpha.md", None, None, None)

    assert step_2_done(world.db, pending, world.read_head(2)) is True


@pytest.mark.parametrize("consolidated", [True, False])
def test_merged_changes_only_the_events_and_the_body_of_the_successor_head(consolidated, tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        first = make_head(store, "First")
        target = make_head(store, "Target", events=2, collides_with=first)
        store.exit_surface(first, kind="superseded", successor=target, linked_by="periodic")
        newcomer = make_head(store, "Newcomer", excerpts=("n1",))
        if not consolidated:
            store.replace_head(dataclasses.replace(store.read_head(target), consolidated=False))
        before = store.read_head(target)
        assert (before.previous, before.linked_by) == (first, "periodic")

        store.exit_surface(newcomer, kind="merged", successor=target, linked_by="read")

        after = store.read_head(target)
        assert after == dataclasses.replace(before, events=(2, 3, 4))  # só os `events` mudam
        assert (after.consolidated, after.linked_by, after.collides_with) == (
            consolidated,
            "periodic",  # o `linked_by` do `merge` ("read") fica em `memories`, não no sucessor
            first,
        )
        assert store.db.get_memory(newcomer) == MemoryRow(
            newcomer, "Newcomer", None, False, target, "read"
        )
        assert "- n1\n" in disk_heads(store.heads.heads_dir)[target].body
