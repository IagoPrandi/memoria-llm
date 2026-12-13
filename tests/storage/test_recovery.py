"""`recovery` (PRD E1, §5.8, M1.5): termina o que a queda deixou registrado, sem varrer os `head`s.

A queda é simulada por um `hook` que levanta `Crash`. Depois, `recover()` direto, ou a abertura de
uma `Store` nova (que o roda), tem de dar o estado do fim normal: o de uma execução idêntica sem
queda, comparado linha a linha no banco e byte a byte na pasta. A saída da `surface` com queda em
cada passo está em `test_surface.py`; aqui ficam a criação de `head`, a idempotência, o
`full_scan` e as bordas do próprio `recover`.
"""

import dataclasses
from dataclasses import dataclass
from pathlib import Path

import pytest

from llm_memory.storage import Layout, RecoveryReport, StorageError, Store, Trigger
from llm_memory.storage import heads as heads_module
from llm_memory.storage.head_format import render_body
from llm_memory.storage.heads import HeadFile, scan_directory

CREATE_POINTS = (
    "before_commit",
    "after_step_1",
    "after_tmp",
    "after_link",
    "after_step_2",
    "after_step_3",
)
# O que a queda em cada ponto de `create_head` deixa: (linhas em `memory_ids`, em `triggers`, em
# `pending_creates`, `.md` publicado, `.md.tmp` presente).
LEFT_BY_THE_CRASH = {
    "before_commit": (0, 0, 0, False, False),
    "after_step_1": (1, 1, 1, False, False),
    "after_tmp": (1, 1, 1, False, True),
    "after_link": (1, 1, 1, True, True),
    "after_step_2": (1, 1, 1, True, False),
    "after_step_3": (1, 1, 0, True, False),
}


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


def crash_at(point: str, occurrence: int = 1):
    """`hook` que levanta `Crash` na `occurrence`-ésima vez que o ponto `point` é chamado."""
    calls = 0

    def hook(name: str) -> None:
        nonlocal calls
        if name == point:
            calls += 1
            if calls == occurrence:
                raise Crash(f"{name}#{occurrence}")

    return hook


def new_event(store: Store) -> int:
    return store.add_event("e", None, None, "2026-12-13T00:00:00Z")


def make_head(store: Store, title: str, *, events: int = 1, hook=None) -> int:
    triggers = [Trigger(new_event(store), ("x", "y")) for _ in range(events)]
    return store.create_head(title, triggers=triggers, hook=hook)


def count(store: Store, table: str) -> int:
    return store.db.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def disk_heads(heads_dir: Path) -> list[HeadFile]:
    return scan_directory(heads_dir)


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
    indexed = {(e.id, e.title, e.name, e.previous, e.events, e.consolidated) for e in store.index}
    on_disk = {
        (f.head.id, f.head.title, f.name, f.head.previous, f.head.events, f.head.consolidated)
        for f in disk_heads(store.heads.heads_dir)
    }
    assert indexed == on_disk


# ------------------------------------------------------------------- create_head com queda


def reference_create(root: Path, title: str = "Ana lives in Santos.") -> dict:
    """O estado de uma criação sem queda, igual à do teste com queda."""
    with Store.open(Layout(root)) as store:
        make_head(store, title)
        return snapshot(store)


def check_create_crash_then_recover(point: str, tmp_path: Path, *, reopen: bool) -> None:
    normal_end = reference_create(tmp_path / "reference")
    layout = Layout(tmp_path / "crashed")
    store = open_store(layout)
    heads_dir = layout.heads_dir
    store.index  # noqa: B018 - monta o índice antes: ele tem de acompanhar a criação e o recovery
    event_id = new_event(store)
    before = snapshot(store)

    with pytest.raises(Crash):
        store.create_head(
            "Ana lives in Santos.", triggers=[Trigger(event_id, ("x", "y"))], hook=crash_at(point)
        )

    ids, triggers, pending, published, temp = LEFT_BY_THE_CRASH[point]
    names = file_names(heads_dir)
    assert (
        count(store, "memory_ids"),
        count(store, "triggers"),
        count(store, "pending_creates"),
    ) == (
        ids,
        triggers,
        pending,
    )
    assert any(name == "ana-lives-in-santos..md" for name in names) is published
    assert any(name.endswith(".md.tmp") for name in names) is temp

    if reopen:
        store.close()
        store = open_store(layout)
        report = store.recovery_report
    else:
        report = store.recover()

    if point == "before_commit":  # nada aconteceu: sem `id`, sem `trigger`, sem `.md`
        assert snapshot(store) == before
        assert (count(store, "memory_ids"), count(store, "triggers")) == (0, 0)
        assert file_names(heads_dir) == []
        assert report.creates_closed == ()
    else:
        assert snapshot(store) == normal_end
        files = [f for f in disk_heads(heads_dir) if f.head.id == 1]
        assert len(files) == 1  # um único `.md` com o `id`
        assert files[0].head.events == (event_id,)
        stored = store.db.triggers_of(1)
        assert stored == [Trigger(event_id, ("x", "y"))]  # os `trigger`s gravados
        assert files[0].body == render_body(stored)
        assert store.db.pending_creates() == []
        assert report.creates_closed == ((1,) if pending else ())
        assert report.heads_republished == ((1,) if not published else ())
    assert report.temp_files_deleted == (1 if temp else 0)
    assert_index_matches_disk(store)
    assert store.recover().did_nothing
    store.close()


@pytest.mark.parametrize("point", CREATE_POINTS)
def test_create_head_crash_then_recover_leaves_one_md_with_the_id_and_the_stored_triggers(
    point, tmp_path
):
    check_create_crash_then_recover(point, tmp_path, reopen=False)


@pytest.mark.parametrize("point", CREATE_POINTS)
def test_create_head_crash_then_reopening_the_store_leaves_one_md_with_the_id_and_the_triggers(
    point, tmp_path
):
    check_create_crash_then_recover(point, tmp_path, reopen=True)


@pytest.mark.parametrize("point", CREATE_POINTS)
def test_create_head_crash_with_the_natural_name_taken_recovers_with_the_id_suffix(point, tmp_path):
    def run(root: Path, hook) -> tuple[Store, dict]:
        store = open_store(Layout(root))
        make_head(store, "Ana lives")
        first_bytes = (store.heads.heads_dir / "ana-lives.md").read_bytes()
        try:
            make_head(store, "ANA LIVES", hook=hook)  # outra caixa: mesmo nome de arquivo
        except Crash:
            assert hook is not None
        return store, {"first_bytes": first_bytes}

    reference, _ = run(tmp_path / "reference", None)
    normal_end = snapshot(reference)
    store, kept = run(tmp_path / "crashed", crash_at(point))

    report = store.recover()

    heads_dir = store.heads.heads_dir
    if point == "before_commit":
        assert file_names(heads_dir) == ["ana-lives.md"]
        assert report.creates_closed == ()
    else:
        assert file_names(heads_dir) == ["ana-lives (2).md", "ana-lives.md"]
        assert snapshot(store) == normal_end
        assert [f.head.id for f in disk_heads(heads_dir) if f.head.title == "ANA LIVES"] == [2]
        assert store.db.pending_creates() == []
    assert (heads_dir / "ana-lives.md").read_bytes() == kept["first_bytes"]  # o primeiro, intacto
    assert_index_matches_disk(store)


def test_recover_publishes_with_the_id_suffix_when_another_head_took_the_natural_name(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        event_id = new_event(store)
        with pytest.raises(Crash):
            store.create_head(
                "Ana", triggers=[Trigger(event_id, ("x",))], hook=crash_at("after_step_1")
            )
        taker = make_head(store, "ana")  # ainda não há `.md` de "Ana": o nome natural está livre
        assert file_names(store.heads.heads_dir) == ["ana.md"]

        report = store.recover()

        assert file_names(store.heads.heads_dir) == ["ana (1).md", "ana.md"]
        assert report.heads_republished == (1,)
        assert store.read_head(1).title == "Ana"
        assert store.read_head(taker).title == "ana"
        assert_index_matches_disk(store)


def test_recover_does_not_republish_a_head_already_published_with_the_id_suffix(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        make_head(store, "Ana")
        with pytest.raises(Crash):
            make_head(store, "ANA", hook=crash_at("after_step_2"))  # publicado como `ana (2).md`
        before = snapshot(store)

        report = store.recover()

        assert report.heads_republished == ()
        assert report.creates_closed == (2,)
        after = snapshot(store)
        assert after["files"] == before["files"]
        assert after["rows"]["pending_creates"] == []


# --------------------------------------------------------- idempotência: o mesmo estado


@dataclass
class Mixed:
    """Tudo pendente de uma vez: uma criação, três saídas (uma de cada tipo) e um `.tmp` solto."""

    store: Store
    layout: Layout


TITLES = ("A old", "B new", "D old", "E target", "F alone", "G created")


def build_mixed(root: Path) -> Mixed:
    """Ids: 1 `superseded` em 2, 3 `merged` em 4, 5 `isolated`, 6 criada; todos param no passo 1."""
    layout = Layout(root)
    store = open_store(layout)
    a, b = make_head(store, TITLES[0]), make_head(store, TITLES[1], events=2)
    d, e = make_head(store, TITLES[2]), make_head(store, TITLES[3], events=2)
    f = make_head(store, TITLES[4])
    exits = (
        (a, {"kind": "superseded", "successor": b, "linked_by": "ingestion"}),
        (d, {"kind": "merged", "successor": e, "linked_by": "read"}),
        (f, {"kind": "isolated"}),
    )
    for leaving, kwargs in exits:
        with pytest.raises(Crash):
            store.exit_surface(leaving, hook=crash_at("after_step_1"), **kwargs)
    with pytest.raises(Crash):
        make_head(store, TITLES[5], hook=crash_at("after_step_1"))
    (layout.heads_dir / "stray.md.tmp").write_bytes(b"left by a crash")
    return Mixed(store, layout)


def reference_recovery(root: Path) -> dict:
    mixed = build_mixed(root)
    mixed.store.recover()
    state = snapshot(mixed.store)
    mixed.store.close()
    return state


def test_recover_finishes_the_creation_and_the_three_exits_and_reports_what_it_did(tmp_path):
    mixed = build_mixed(tmp_path / "dados")
    store = mixed.store
    assert (count(store, "pending_creates"), count(store, "pending_exits")) == (1, 3)

    report = store.recover()

    assert report == RecoveryReport(
        temp_files_deleted=1,
        heads_republished=(6,),
        creates_closed=(6,),
        successors_updated=(1, 3),  # `isolated` não tem passo 2
        leaving_files_deleted=(1, 3, 5),
        exits_closed=(1, 3, 5),
        stale_files_deleted=(),
    )
    assert not report.did_nothing
    assert (count(store, "pending_creates"), count(store, "pending_exits")) == (0, 0)
    assert sorted(file_names(mixed.layout.heads_dir)) == ["b-new.md", "e-target.md", "g-created.md"]
    assert_index_matches_disk(store)


def test_the_report_has_only_counts_and_ids_never_a_title_or_an_excerpt(tmp_path):
    mixed = build_mixed(tmp_path / "dados")

    report = mixed.store.recover()

    text = repr(report)
    for title in TITLES:
        assert title not in text
    for field in dataclasses.fields(report):
        value = getattr(report, field.name)
        assert isinstance(value, int) or all(isinstance(item, int) for item in value)


def test_recover_repeated_gives_the_same_state_and_the_second_run_does_nothing(tmp_path):
    mixed = build_mixed(tmp_path / "dados")
    store = mixed.store

    store.recover()
    after_first = snapshot(store)
    second = store.recover()
    third = store.recover()

    assert second.did_nothing
    assert third == second == RecoveryReport()
    assert snapshot(store) == after_first
    assert after_first == reference_recovery(tmp_path / "reference")
    store.close()
    with Store.open(mixed.layout) as reopened:  # e uma abertura nova também não muda nada
        assert reopened.recovery_report.did_nothing
        assert snapshot(reopened) == after_first


# Quantas vezes cada ponto do `recover` é chamado no cenário misto (uma criação e três saídas).
RECOVERY_HOOK_CALLS = {
    "after_temp_cleanup": 1,
    "after_tmp": 3,  # a criação refeita, a `superseded` e a `merged`
    "after_link": 1,
    "after_create_step_2": 1,
    "after_create_step_3": 1,
    "after_exit_step_2": 3,
    "after_exit_step_3": 3,
    "after_exit_step_4": 3,
}
INTERRUPTIONS = [
    (point, occurrence)
    for point, calls in RECOVERY_HOOK_CALLS.items()
    for occurrence in range(1, calls + 1)
]


@pytest.mark.parametrize("reopen", [False, True], ids=["recover", "reopen"])
@pytest.mark.parametrize(("point", "occurrence"), INTERRUPTIONS)
def test_recover_interrupted_in_the_middle_and_repeated_gives_the_same_state(
    point, occurrence, reopen, tmp_path
):
    normal_end = reference_recovery(tmp_path / "reference")
    mixed = build_mixed(tmp_path / "crashed")
    store = mixed.store

    with pytest.raises(Crash):
        store.recover(hook=crash_at(point, occurrence))

    if reopen:
        store.close()
        store = open_store(mixed.layout)  # a abertura roda o `recovery` que terminou o trabalho
        assert not store.recovery_report.did_nothing or point == "after_exit_step_4"
    else:
        store.recover()

    assert snapshot(store) == normal_end
    assert store.recover().did_nothing
    assert_index_matches_disk(store)
    store.close()


def test_recover_calls_each_hook_point_the_expected_number_of_times(tmp_path):
    mixed = build_mixed(tmp_path / "dados")
    calls: list[str] = []

    mixed.store.recover(hook=calls.append)

    counted = {name: calls.count(name) for name in set(calls)}
    assert counted == RECOVERY_HOOK_CALLS


# ------------------------------------------------------------ não varre; lê no máximo dois `.md`


def test_recover_reads_at_most_two_files_per_row_and_never_scans_the_heads(tmp_path, monkeypatch):
    layout = Layout(tmp_path / "dados")
    with Store.open(layout) as store:
        ids = [make_head(store, f"Head {n:02d}") for n in range(1, 31)]
        with pytest.raises(Crash):
            store.exit_surface(
                ids[0],
                kind="superseded",
                successor=ids[1],
                linked_by="read",
                hook=crash_at("after_step_1"),
            )
        event_id = new_event(store)
        with pytest.raises(Crash):
            store.create_head(
                "Head 99", triggers=[Trigger(event_id, ("x",))], hook=crash_at("after_step_1")
            )
    reads: list[str] = []
    original = heads_module._read

    def spy(path):
        reads.append(path.name)
        return original(path)

    def refuse_scan(*args, **kwargs):
        raise AssertionError("the recovery must not scan the heads folder")

    monkeypatch.setattr(heads_module, "_read", spy)
    monkeypatch.setattr(heads_module, "scan_directory", refuse_scan)

    with Store.open(layout) as reopened:  # a abertura roda o `recovery`
        assert reopened.heads._index is None  # nem o índice (que varre) foi montado
        assert reopened.recovery_report.exits_closed == (1,)
        assert reopened.recovery_report.heads_republished == (31,)

    assert sorted(reads) == ["head-01.md", "head-02.md"]  # sucessor e `leaving`; a criação: 0
    # (a criação nova não lê nada: nem `head-99.md` nem `head-99 (31).md` existiam)


def test_recover_without_full_scan_leaves_a_stale_md_with_no_pending_row_alone(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        old = make_head(store, "Old")
        new = make_head(store, "New")
        stale_bytes = (store.heads.heads_dir / "old.md").read_bytes()
        store.exit_surface(old, kind="superseded", successor=new, linked_by="read")
        (store.heads.heads_dir / "old.md").write_bytes(stale_bytes)  # reapareceu depois da queda

        report = store.recover()

        assert report.stale_files_deleted == ()
        assert file_names(store.heads.heads_dir) == ["new.md", "old.md"]


# ------------------------------------------------------------------------------- full_scan


def stale_scenario(kind: str, root: Path) -> tuple[Store, int, bytes, dict]:
    """Uma saída que terminou; o `.md` de `leaving` reaparece (queda de energia, achado 13)."""
    store = open_store(Layout(root))
    leaving = make_head(store, "Old", events=1)
    successor = make_head(store, "New", events=2)
    leaving_bytes = (store.heads.heads_dir / "old.md").read_bytes()
    kwargs = {} if kind == "isolated" else {"successor": successor, "linked_by": "read"}
    store.exit_surface(leaving, kind=kind, **kwargs)
    finished = snapshot(store)
    (store.heads.heads_dir / "old.md").write_bytes(leaving_bytes)
    return store, leaving, leaving_bytes, finished


@pytest.mark.parametrize("kind", ["superseded", "isolated", "merged"])
def test_full_scan_deletes_an_md_whose_id_is_already_in_memories_with_no_pending_row(
    kind, tmp_path
):
    store, leaving, _, finished = stale_scenario(kind, tmp_path / "dados")
    assert store.db.pending_exits() == []  # sem linha de `pending_exits`
    assert store.db.get_memory(leaving) is not None  # o `id` já está em `memories`

    report = store.recover(full_scan=True)

    assert report.stale_files_deleted == (leaving,)
    assert snapshot(store) == finished  # estado do fim normal: o `.md` de `leaving` sumiu
    assert_index_matches_disk(store)
    store.close()


def test_full_scan_after_the_guided_recovery_counts_a_leaving_file_only_once(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        old = make_head(store, "Old")
        new = make_head(store, "New")
        with pytest.raises(Crash):
            store.exit_surface(
                old,
                kind="superseded",
                successor=new,
                linked_by="read",
                hook=crash_at("after_step_2"),
            )

        report = store.recover(full_scan=True)

        assert report.leaving_files_deleted == (old,)  # o guiado apagou
        assert report.stale_files_deleted == ()  # e a varredura não achou mais nada
        assert store.read_head(new).previous == old


def test_full_scan_keeps_every_md_whose_id_is_not_in_memories(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        make_head(store, "One")
        make_head(store, "Two")
        before = snapshot(store)

        report = store.recover(full_scan=True)

        assert report.did_nothing
        assert snapshot(store) == before


def test_full_scan_interrupted_and_repeated_gives_the_same_state(tmp_path):
    store, leaving, _, finished = stale_scenario("superseded", tmp_path / "dados")
    with pytest.raises(Crash):
        store.recover(full_scan=True, hook=crash_at("after_stale_delete"))

    report = store.recover(full_scan=True)

    assert report.stale_files_deleted == ()  # já tinha sido apagado antes da queda
    assert snapshot(store) == finished
    assert store.recover(full_scan=True).did_nothing


def test_opening_the_store_does_not_run_the_full_scan(tmp_path):
    store, leaving, leaving_bytes, _ = stale_scenario("isolated", tmp_path / "dados")
    store.close()

    with Store.open(Layout(tmp_path / "dados")) as reopened:
        assert reopened.recovery_report.stale_files_deleted == ()
        assert file_names(reopened.heads.heads_dir) == ["new.md", "old.md"]
        assert (reopened.heads.heads_dir / "old.md").read_bytes() == leaving_bytes


# -------------------------------------------------------------- bordas do `recover`


def test_recover_with_nothing_pending_does_nothing(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        make_head(store, "One")
        before = snapshot(store)

        assert store.recover() == RecoveryReport()
        assert snapshot(store) == before


def test_recover_deletes_only_md_tmp_files(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        make_head(store, "One")
        heads_dir = store.heads.heads_dir
        for name in ("a.md.tmp", "b.md.tmp"):
            (heads_dir / name).write_bytes(b"lixo")
        for name in ("notes.txt", "Thumbs.db", "x.tmp"):
            (heads_dir / name).write_bytes(b"not ours")

        report = store.recover()

        assert report.temp_files_deleted == 2
        assert file_names(heads_dir) == ["Thumbs.db", "notes.txt", "one.md", "x.tmp"]


def test_recover_closes_an_exit_whose_leaving_file_is_already_deleted(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        old = make_head(store, "Old")
        new = make_head(store, "New")
        with pytest.raises(Crash):
            store.exit_surface(
                old,
                kind="superseded",
                successor=new,
                linked_by="read",
                hook=crash_at("after_step_3"),
            )
        assert file_names(store.heads.heads_dir) == ["new.md"]

        report = store.recover()

        assert report.leaving_files_deleted == ()
        assert report.successors_updated == ()  # o passo 2 já estava feito
        assert report.exits_closed == (old,)
        assert store.db.pending_exits() == []


def test_recover_does_not_delete_a_file_of_another_head_that_reused_the_leaving_name(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        old = make_head(store, "Old")
        new = make_head(store, "New")
        with pytest.raises(Crash):
            store.exit_surface(
                old,
                kind="superseded",
                successor=new,
                linked_by="read",
                hook=crash_at("after_step_3"),
            )
        reused = make_head(store, "OLD")  # o nome `old.md` ficou livre e foi reaproveitado
        assert store.index.get(reused).name == "old.md"

        report = store.recover()

        assert report.leaving_files_deleted == ()
        assert report.exits_closed == (old,)
        assert store.read_head(reused).title == "OLD"  # o `head` vivo continua lá
        assert file_names(store.heads.heads_dir) == ["new.md", "old.md"]


def crash_exit_after_step_1(store: Store) -> tuple[int, int]:
    old, new = make_head(store, "Old"), make_head(store, "New")
    with pytest.raises(Crash):
        store.exit_surface(
            old, kind="superseded", successor=new, linked_by="read", hook=crash_at("after_step_1")
        )
    return old, new


def test_recover_refuses_a_successor_that_already_has_another_previous(tmp_path):
    layout = Layout(tmp_path / "dados")
    with Store.open(layout) as store:
        old, new = crash_exit_after_step_1(store)
        other = dataclasses.replace(store.read_head(new), previous=77, linked_by="periodic")
        store.replace_head(other)
        before = snapshot(store)

        with pytest.raises(StorageError, match="already has previous 77"):
            store.recover()

        assert snapshot(store) == before  # nada foi sobrescrito; a linha continua
        assert [row.memory_id for row in store.db.pending_exits()] == [old]
    with pytest.raises(StorageError, match="already has previous 77"):
        Store.open(layout)  # a abertura também recusa, em vez de esconder o problema


def test_recover_refuses_when_the_successor_file_is_missing(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        old, _ = crash_exit_after_step_1(store)
        (store.heads.heads_dir / "new.md").unlink()

        with pytest.raises(StorageError, match="successor file new.md is missing"):
            store.recover()

        assert [row.memory_id for row in store.db.pending_exits()] == [old]
        assert (store.heads.heads_dir / "old.md").exists()


def test_recover_refuses_a_successor_file_that_belongs_to_another_head(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        old, _ = crash_exit_after_step_1(store)
        other = make_head(store, "Other")
        heads_dir = store.heads.heads_dir
        (heads_dir / "new.md").write_bytes((heads_dir / "other.md").read_bytes())

        with pytest.raises(StorageError, match=f"has head id {other}, expected 2"):
            store.recover()

        assert [row.memory_id for row in store.db.pending_exits()] == [old]


def test_recover_keeps_a_built_index_coherent_through_creation_and_exits(tmp_path):
    mixed = build_mixed(tmp_path / "dados")
    store = mixed.store
    assert len(store.index) > 0  # montado antes do `recover`

    store.recover()

    assert_index_matches_disk(store)
    assert store.index.get(1) is None  # saiu da `surface`
    assert store.index.get(6) is not None  # criada pelo `recovery`
    assert store.index.get(2).previous == 1  # sucessor trocado pelo passo 2 refeito
    assert store.index.get(4).events == (4, 5, 6)  # `merged`: events do destino regerados


def test_full_scan_removes_a_stale_md_from_an_index_built_after_it_reappeared(tmp_path):
    store, leaving, leaving_bytes, finished = stale_scenario("isolated", tmp_path / "dados")
    store.close()
    with Store.open(Layout(tmp_path / "dados")) as reopened:
        assert reopened.index.get(leaving) is not None  # o índice foi montado com o `.md` velho

        reopened.recover(full_scan=True)

        assert reopened.index.get(leaving) is None
        assert_index_matches_disk(reopened)
        assert snapshot(reopened) == finished


def test_recover_processes_the_pending_creates_in_memory_id_order(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        for title in ("Ana", "ANA"):  # o mesmo nome de arquivo: quem vem primeiro fica com ele
            event_id = new_event(store)
            with pytest.raises(Crash):
                store.create_head(
                    title, triggers=[Trigger(event_id, ("x",))], hook=crash_at("after_step_1")
                )

        report = store.recover()

        assert report.creates_closed == report.heads_republished == (1, 2)
        assert store.index.get(1).name == "ana.md"
        assert store.index.get(2).name == "ana (2).md"


def test_recover_processes_the_pending_exits_in_memory_id_order(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        a, b, c = (make_head(store, title) for title in ("A", "B", "C"))
        for leaving, successor in ((a, b), (b, c)):  # `b` sai antes de o passo 2 de `a` ser feito
            with pytest.raises(Crash):
                store.exit_surface(
                    leaving,
                    kind="superseded",
                    successor=successor,
                    linked_by="read",
                    hook=crash_at("after_step_1"),
                )

        report = store.recover()

        assert report.exits_closed == (a, b)
        assert file_names(store.heads.heads_dir) == ["c.md"]
        assert store.read_head(c).previous == b


def test_recover_republishes_with_the_collides_with_and_the_title_of_the_pending_row(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as store:
        first = make_head(store, "Ana")
        event_id = new_event(store)
        with pytest.raises(Crash):
            store.create_head(
                "Ana",
                triggers=[Trigger(event_id, ("x",))],
                collides_with=first,
                hook=crash_at("after_step_1"),
            )

        store.recover()

        republished = store.read_head(2)
        assert (republished.title, republished.collides_with, republished.consolidated) == (
            "Ana",
            first,
            False,
        )
        assert store.index.ids_for_title("Ana") == [1, 2]
