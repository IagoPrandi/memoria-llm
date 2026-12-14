"""Os cinco resultados da `consolidation` no armazenamento (PRD E3, M3.2; §5.3): sem LLM.

`record_merge`, `record_supersede`, `record_branch`, `record_late_event` e `record_new_root`
(fachada `Store`): cada uma é uma transação que aplica o efeito e grava a linha de `decisions`;
a falha em `before_commit` deixa o banco igual ao de antes; as recusas não gravam nada.
`path_to_root` e o `UPDATE`/`DELETE` em `decisions` recusados pelo banco fecham a M3.2.
"""

import sqlite3
from dataclasses import dataclass

import pytest

from llm_memory.storage import Decision, HeadRow, Layout, MemoryRow, StorageError, Store, Trigger
from llm_memory.storage.check import check

SECRET_TITLE = "titulo-secreto-nao-vaza"
SECRET_TEXT = "texto-secreto-nao-vaza"
META = {"linked_by": "ingestion", "model": "modelo-x", "decided_at": "2026-12-13T10:00:00Z"}
OUTCOMES = ("merge", "supersede", "branch", "late_event", "new_root")
SNAPSHOT_TABLES = (
    "events",
    "memory_ids",
    "memories",
    "triggers",
    "heads",
    "decisions",
    "sqlite_sequence",
)


class InjectedFailure(Exception):
    """Falha injetada pelo teste (nunca é uma exceção do SQLite)."""


def fail_at_commit(name: str) -> None:
    raise InjectedFailure(name)


@pytest.fixture
def layout(tmp_path):
    return Layout(tmp_path / "dados")


@pytest.fixture
def store(layout):
    with Store.open(layout) as opened:
        yield opened


def snapshot(store: Store) -> dict[str, list[tuple]]:
    """Conteúdo de todas as tabelas (inclui `sqlite_sequence`, que guarda os `id`s alocados)."""
    return {
        table: store.db.conn.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
        for table in SNAPSHOT_TABLES
    }


def new_event(store: Store, text: str = "e") -> int:
    return store.add_event(text, None, None, "2026-12-13T00:00:00Z")


def new_head(store: Store, title: str = "t", text: str = "e") -> int:
    return store.create_head(title, triggers=[Trigger(new_event(store, text), ("e",), "d", False)])


def apply(store: Store, outcome: str, new: int, target: int | None, **overrides) -> None:
    arguments = {**META, **overrides}
    operation = getattr(store, f"record_{outcome}")
    if outcome == "new_root":
        operation(new, **arguments)
    else:
        operation(new, target, **arguments)


@dataclass(frozen=True)
class World:
    """Todas as situações que os resultados pedem: cadeia R2 -> R1 -> R0 e mais.

    `r0` e `r1` estão nas `depths` (`r1` com `previous = r0`); `r2` é `head` consolidado com
    `previous = r1`; `other` é `head` consolidado e sem `previous`; `isolated` e `merged` estão em
    `memories`; `pending` é o `head` `pending` que recebe o resultado (`title` e texto secretos).
    """

    r0: int
    r1: int
    r2: int
    other: int
    isolated: int
    merged: int
    pending: int


@pytest.fixture
def world(store) -> World:
    r0 = new_head(store, "r0")
    store.record_new_root(r0, **META)
    r1 = new_head(store, "r1")
    store.record_supersede(r1, r0, **META)
    r2 = new_head(store, "r2")
    store.record_supersede(r2, r1, **META)
    other = new_head(store, "other")
    store.record_new_root(other, **META)
    isolated = new_head(store, "isolated")
    store.record_late_event(isolated, r0, **META)
    merged = new_head(store, "merged")
    store.record_merge(merged, other, **META)
    pending = new_head(store, SECRET_TITLE, SECRET_TEXT)
    return World(r0, r1, r2, other, isolated, merged, pending)


def decision_of(store: Store, memory_id: int) -> tuple:
    decision = store.get_decision(memory_id)
    assert decision is not None
    return (
        decision.memory_id,
        decision.outcome,
        decision.target_id,
        decision.linked_by,
        decision.model,
        decision.decided_at,
    )


def target_of(world: World, outcome: str) -> int | None:
    return {
        "merge": world.other,
        "supersede": world.other,
        "branch": world.r1,
        "late_event": world.r1,
        "new_root": None,
    }[outcome]


def refused(store: Store, rule: str, outcome: str, new: int, target: int | None, **overrides):
    """A operação é recusada (`StorageError` com o caminho e a regra), o banco não muda e a
    mensagem não traz texto."""
    before = snapshot(store)

    with pytest.raises(StorageError, match=rule) as error:
        apply(store, outcome, new, target, **overrides)

    assert str(store.db.path) in str(error.value)
    assert SECRET_TITLE not in str(error.value)
    assert SECRET_TEXT not in str(error.value)
    assert snapshot(store) == before
    assert not store.db.conn.in_transaction


# ---------------------------------------------------------------- um teste por resultado


def test_merge_exits_the_new_memory_as_merged_and_records_the_decision(store, world):
    new_events = [t.event_id for t in store.triggers_of(world.pending)]
    other_before = store.get_head(world.other)

    store.record_merge(
        world.pending, world.other, linked_by="periodic", model="m-1", decided_at="2026-12-13"
    )

    assert store.get_head(world.pending) is None
    assert store.get_memory(world.pending) == MemoryRow(
        world.pending, SECRET_TITLE, None, False, world.other, "periodic"
    )
    assert store.get_head(world.other) == other_before
    absorbed = {t.event_id for t in store.triggers_of(world.other)}
    assert set(new_events) <= absorbed
    assert decision_of(store, world.pending) == (
        world.pending,
        "merge",
        world.other,
        "periodic",
        "m-1",
        "2026-12-13",
    )


def test_supersede_exits_the_head_as_superseded_and_the_new_one_takes_its_place(store, world):
    previous_before = store.get_head(world.r2)
    assert previous_before.previous_id == world.r1

    store.record_supersede(world.pending, world.r2, **META)

    assert store.get_head(world.r2) is None
    assert store.get_memory(world.r2) == MemoryRow(
        world.r2, "r2", world.r1, False, None, "ingestion"
    )
    assert store.get_head(world.pending) == HeadRow(
        world.pending, SECRET_TITLE, world.r2, "ingestion", True
    )
    assert decision_of(store, world.pending) == (
        world.pending,
        "supersede",
        world.r2,
        "ingestion",
        "modelo-x",
        "2026-12-13T10:00:00Z",
    )


def test_branch_gives_the_new_memory_a_previous_in_the_depths(store, world):
    r1_before = store.get_memory(world.r1)
    r2_before = store.get_head(world.r2)

    store.record_branch(world.pending, world.r1, linked_by="periodic", model="m", decided_at="d")

    assert store.get_head(world.pending) == HeadRow(
        world.pending, SECRET_TITLE, world.r1, "periodic", True
    )
    assert store.get_memory(world.r1) == r1_before
    assert store.get_head(world.r2) == r2_before  # o outro ramo continua na `surface`
    assert decision_of(store, world.pending) == (
        world.pending,
        "branch",
        world.r1,
        "periodic",
        "m",
        "d",
    )


def test_late_event_exits_the_new_memory_as_isolated_and_the_target_stays_in_the_record(
    store, world
):
    r1_before = store.get_memory(world.r1)

    store.record_late_event(world.pending, world.r1, **META)

    assert store.get_head(world.pending) is None
    # `linked_by` não fica na `memory` isolada (o `CHECK` proíbe); só a `decision` o guarda
    assert store.get_memory(world.pending) == MemoryRow(
        world.pending, SECRET_TITLE, None, True, None, None
    )
    assert store.get_memory(world.r1) == r1_before
    assert decision_of(store, world.pending) == (
        world.pending,
        "late_event",
        world.r1,
        "ingestion",
        "modelo-x",
        "2026-12-13T10:00:00Z",
    )


def test_new_root_consolidates_the_new_memory_without_a_previous(store, world):
    store.record_new_root(world.pending, linked_by="periodic", model="m", decided_at="d")

    assert store.get_head(world.pending) == HeadRow(world.pending, SECRET_TITLE, None, None, True)
    assert store.get_memory(world.pending) is None
    assert decision_of(store, world.pending) == (
        world.pending,
        "new_root",
        None,
        "periodic",
        "m",
        "d",
    )


def test_get_decision_returns_the_whole_row_and_none_without_a_decision(store, world):
    decision = store.get_decision(world.merged)

    assert isinstance(decision, Decision)
    assert decision.id > 0
    assert decision.target_id == world.other
    assert store.get_decision(world.pending) is None
    assert store.get_decision(9999) is None


# ---------------------------------------------------------------- falha em before_commit


@pytest.mark.parametrize("outcome", OUTCOMES)
def test_failure_at_before_commit_leaves_every_table_as_before(store, world, outcome):
    target = target_of(world, outcome)
    before = snapshot(store)

    with pytest.raises(InjectedFailure):
        apply(store, outcome, world.pending, target, hook=fail_at_commit)

    assert snapshot(store) == before
    assert not store.db.conn.in_transaction
    # a mesma operação, sem falha, funciona: o cenário não recusava por outro motivo
    apply(store, outcome, world.pending, target)
    assert snapshot(store) != before
    assert store.get_decision(world.pending) is not None


@pytest.mark.parametrize("outcome", OUTCOMES)
def test_hook_runs_inside_the_transaction_after_effect_and_decision(store, world, outcome):
    seen = []

    def hook(name):
        seen.append(
            (name, store.db.conn.in_transaction, store.get_decision(world.pending) is not None)
        )

    apply(store, outcome, world.pending, target_of(world, outcome), hook=hook)

    assert seen == [("before_commit", True, True)]
    assert not store.db.conn.in_transaction


# ---------------------------------------------------------------- recusas comuns


@pytest.mark.parametrize("outcome", OUTCOMES)
def test_a_consolidated_new_is_refused(store, world, outcome):
    refused(store, "already consolidated", outcome, world.other, target_of(world, outcome))


@pytest.mark.parametrize("outcome", OUTCOMES)
def test_a_new_that_is_not_a_head_is_refused(store, world, outcome):
    target = target_of(world, outcome)
    refused(store, "is not in heads", outcome, world.r1, target)  # já está em `memories`
    refused(store, "is not in heads", outcome, 9999, target)  # não existe


@pytest.mark.parametrize("outcome", OUTCOMES)
def test_a_new_that_already_has_a_previous_is_refused(store, world, outcome):
    store.db.conn.execute(
        "UPDATE heads SET previous_id = ?, linked_by = 'ingestion' WHERE id = ?",
        (world.r0, world.pending),
    )

    refused(store, "already has a previous", outcome, world.pending, target_of(world, outcome))


@pytest.mark.parametrize("outcome", OUTCOMES)
def test_a_new_that_already_has_a_decision_is_refused(store, world, outcome):
    store.db.conn.execute(
        "INSERT INTO decisions (memory_id, outcome, target_id, linked_by, model, decided_at) "
        "VALUES (?, 'new_root', NULL, 'ingestion', 'm', 'd')",
        (world.pending,),
    )

    refused(store, "already has a decision", outcome, world.pending, target_of(world, outcome))


@pytest.mark.parametrize("outcome", OUTCOMES)
@pytest.mark.parametrize("linked_by", ["", "manual", "Ingestion"])
def test_linked_by_outside_the_two_values_is_refused(store, world, outcome, linked_by):
    refused(
        store,
        "linked_by must be one of ingestion, periodic",
        outcome,
        world.pending,
        target_of(world, outcome),
        linked_by=linked_by,
    )


@pytest.mark.parametrize("outcome", OUTCOMES)
@pytest.mark.parametrize("model", ["", "   "])
def test_an_empty_model_is_refused(store, world, outcome, model):
    refused(store, "model is empty", outcome, world.pending, target_of(world, outcome), model=model)


@pytest.mark.parametrize("outcome", OUTCOMES)
@pytest.mark.parametrize("decided_at", ["", "   "])
def test_an_empty_decided_at_is_refused(store, world, outcome, decided_at):
    refused(
        store,
        "decided_at is empty",
        outcome,
        world.pending,
        target_of(world, outcome),
        decided_at=decided_at,
    )


# ---------------------------------------------------------------- recusas do alvo


@pytest.mark.parametrize("outcome", ["branch", "late_event"])
@pytest.mark.parametrize(
    ("which", "rule"),
    [
        ("pending", "is a head, not a memory of the depths"),
        ("r2", "is a head, not a memory of the depths"),
        ("isolated", "is isolated"),
        ("merged", "is merged"),
        (9999, "is not in memories"),
    ],
)
def test_branch_and_late_event_refuse_a_target_outside_the_open_depths(
    store, world, outcome, which, rule
):
    target = which if isinstance(which, int) else getattr(world, which)

    refused(store, rule, outcome, world.pending, target)


@pytest.mark.parametrize("outcome", ["merge", "supersede"])
@pytest.mark.parametrize(
    ("which", "rule"),
    [
        ("pending", "is not consolidated"),  # outro `head` ainda `pending`
        ("r1", "is not in heads"),  # `memory` das `depths`
        ("isolated", "is not in heads"),
        (9999, "is not in heads"),
    ],
)
def test_merge_and_supersede_refuse_a_target_that_is_not_a_consolidated_head(
    store, world, outcome, which, rule
):
    other_pending = new_head(store, "outro", "outro")
    target = other_pending if which == "pending" else which
    if isinstance(target, str):
        target = getattr(world, target)

    refused(store, rule, outcome, world.pending, target)


@pytest.mark.parametrize("outcome", ["merge", "supersede"])
def test_merge_and_supersede_refuse_the_new_memory_as_its_own_target(store, world, outcome):
    refused(store, "is not consolidated", outcome, world.pending, world.pending)


def test_merge_still_refuses_an_event_in_common(store):
    event = new_event(store, SECRET_TEXT)
    head = store.create_head("a", triggers=[Trigger(event, ("e",), "d", False)])
    store.record_new_root(head, **META)
    new = store.create_head(SECRET_TITLE, triggers=[Trigger(event, ("e",), "d", False)])

    refused(store, "shares events", "merge", new, head)


def test_supersede_still_refuses_an_unlinkable_state_of_the_exit(store, world):
    # H sai como `superseded` com `previous` que não está em `memories` (chave estrangeira)
    store.db.conn.execute("PRAGMA foreign_keys=OFF")
    store.db.conn.execute(
        "UPDATE heads SET previous_id = 9999, linked_by = 'ingestion' WHERE id = ?", (world.other,)
    )
    store.db.conn.execute("PRAGMA foreign_keys=ON")

    refused(store, "which is not in memories", "supersede", world.pending, world.other)


# ---------------------------------------------------------------- decisions é imutável


def test_update_and_delete_on_decisions_are_refused_by_the_database(store, world):
    before = snapshot(store)

    for sql in (
        "UPDATE decisions SET model = 'outro'",
        "UPDATE decisions SET outcome = 'branch' WHERE memory_id = ?",
        "DELETE FROM decisions",
        "DELETE FROM decisions WHERE memory_id = ?",
    ):
        params = (world.merged,) if "?" in sql else ()
        with pytest.raises(sqlite3.IntegrityError, match="decisions is immutable"):
            store.db.conn.execute(sql, params)

    assert snapshot(store) == before


def insert_decision(store: Store, memory_id: int, outcome: str, target, linked_by="ingestion"):
    store.db.conn.execute(
        "INSERT INTO decisions (memory_id, outcome, target_id, linked_by, model, decided_at) "
        "VALUES (?, ?, ?, ?, 'm', 'd')",
        (memory_id, outcome, target, linked_by),
    )


def test_the_schema_refuses_new_root_with_a_target_and_the_others_without(store, world):
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_decision(store, world.pending, "new_root", world.other)
    for outcome in ("merge", "supersede", "branch", "late_event"):
        with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
            insert_decision(store, world.pending, outcome, None)


def test_the_schema_refuses_an_unknown_outcome_or_linked_by(store, world):
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_decision(store, world.pending, "split", world.other)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_decision(store, world.pending, "merge", world.other, linked_by="manual")


def test_the_schema_refuses_two_decisions_for_the_same_memory(store, world):
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        insert_decision(store, world.merged, "new_root", None)


def test_the_schema_refuses_a_decision_for_an_unknown_memory(store, world):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_decision(store, 9999, "new_root", None)
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_decision(store, world.pending, "merge", 9999)


# ---------------------------------------------------------------- path_to_root


def test_path_to_root_of_a_head_with_a_two_level_chain(store, world):
    assert store.path_to_root(world.r2) == [world.r2, world.r1, world.r0]


def test_path_to_root_of_a_memory_of_the_depths(store, world):
    assert store.path_to_root(world.r1) == [world.r1, world.r0]


def test_path_to_root_of_a_root_is_only_itself(store, world):
    assert store.path_to_root(world.r0) == [world.r0]  # raiz que já está nas `depths`
    assert store.path_to_root(world.other) == [world.other]  # raiz que ainda é `head`


def test_path_to_root_of_a_pending_head_and_of_isolated_and_merged_memories(store, world):
    assert store.path_to_root(world.pending) == [world.pending]
    assert store.path_to_root(world.isolated) == [world.isolated]
    assert store.path_to_root(world.merged) == [world.merged]


def test_path_to_root_follows_a_branch(store, world):
    store.record_branch(world.pending, world.r1, **META)

    assert store.path_to_root(world.pending) == [world.pending, world.r1, world.r0]


def test_path_to_root_of_an_unknown_id_is_an_error_not_an_empty_list(store, world):
    with pytest.raises(StorageError, match="9999 is neither a head nor a memory") as error:
        store.path_to_root(9999)

    assert str(store.db.path) in str(error.value)


def test_path_to_root_refuses_a_chain_that_loops(store, world):
    store.db.conn.execute("DROP TRIGGER memories_no_update")
    store.db.conn.execute(
        "UPDATE memories SET previous_id = ?, linked_by = 'ingestion' WHERE id = ?",
        (world.r1, world.r0),
    )

    with pytest.raises(StorageError, match="loops at"):
        store.path_to_root(world.r2)


def test_path_to_root_refuses_a_previous_that_is_not_in_memories(store, world):
    store.db.conn.execute("PRAGMA foreign_keys=OFF")
    store.db.conn.execute(
        "UPDATE heads SET previous_id = 9999, linked_by = 'ingestion' WHERE id = ?",
        (world.pending,),
    )

    with pytest.raises(StorageError, match="previous 9999 is not in memories"):
        store.path_to_root(world.pending)


# ---------------------------------------------------------------- integração


def test_check_is_clean_on_a_v2_database_with_the_five_outcomes_applied(tmp_path):
    home = tmp_path / "dados"
    with Store.open(Layout(home)) as store:
        r0 = new_head(store, "r0")
        store.record_new_root(r0, **META)  # new_root
        base = new_head(store, "base")
        store.record_supersede(base, r0, **META)  # supersede
        again = new_head(store, "again")
        store.record_merge(again, base, **META)  # merge
        branch = new_head(store, "branch")
        store.record_branch(branch, r0, **META)  # branch
        late = new_head(store, "late")
        store.record_late_event(late, r0, **META)  # late_event
        outcomes = [
            d.outcome for d in (store.get_decision(i) for i in (r0, base, again, branch, late))
        ]

    assert outcomes == ["new_root", "supersede", "merge", "branch", "late_event"]
    assert check(home) == []
