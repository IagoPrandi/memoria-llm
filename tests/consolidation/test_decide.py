"""Passo 3 (PRD E3, M3.3.2): a chamada 2 e as cinco regras de conferência da §5.5.

Cada recusa deixa a `memory` `pending`, sem linha em `decisions`, com `id` e regra, sem texto.
"""

import pytest
from support import (
    DECIDED_AT,
    LINKED_BY,
    MODEL,
    add_event,
    assert_stays_pending,
    call_1,
    call_2,
    now,
)

from llm_memory.consolidation.decide import OUTCOMES, SYSTEM_CALL_2
from llm_memory.consolidation.run import consolidate_event
from llm_memory.llm import FakeClient
from llm_memory.storage import StorageError

SYSTEM_CALL_2_LITERAL = """\
You maintain a long-term memory of facts about a user as trees: each memory may point to the older memory it replaces or refines (its previous). CURRENT memories are the leaves; OLDER memories were replaced and are kept below.
For each NEW memory below you see the related trees: each CURRENT memory and its chain of OLDER memories down to the root, with the excerpts that justify each one.
Choose exactly one outcome per new memory:
- merge: the new memory states the same fact as a CURRENT memory (same or different wording, no new value). target = that CURRENT memory.
- supersede: the new memory gives a new value of the fact in a CURRENT memory, or refines it with a more specific state, so the CURRENT one is no longer the latest. target = that CURRENT memory.
- branch: the new memory is a different fact that continues or details an OLDER memory, without replacing anything. target = the most specific OLDER memory it continues. Never a CURRENT memory.
- A new memory that only adds a detail, a part, an example or a next step to a CURRENT memory that stays true is new_root, not supersede and not branch.
- late_event: the new memory repeats the fact of an OLDER memory (an old value reported late), not the current one. target = that OLDER memory.
- new_root: none of the above. target = "".
Only use ids shown for that new memory. Never supersede or merge on topic alone."""  # noqa: E501


class ActingClient(FakeClient):
    """`FakeClient` que, na chamada 2, mexe no banco antes de responder (outro processo)."""

    def __init__(self, replies, action):
        super().__init__(replies)
        self.action = action

    def complete_json(self, *, system, messages, schema):
        if len(self.calls) == 1:
            self.action()
        return super().complete_json(system=system, messages=messages, schema=schema)


def run(store, world, client):
    return consolidate_event(store, client, world.event, linked_by=LINKED_BY, model=MODEL, now=now)


def refuse_n1(store, world, decision, related=None):
    """n1 propõe `decision` (outcome, target); n2 não tem relacionados e vira `new_root`."""
    related = related or [world.home, world.car]
    client = FakeClient([call_1({world.n1: related, world.n2: []}), call_2((world.n1, *decision))])
    result = run(store, world, client)
    n2 = store.get_decision(world.n2)
    assert n2 is not None and n2.outcome == "new_root"  # a recusa de n1 não impede n2
    return result


def test_the_system_prompt_of_call_2_is_the_measured_one():
    assert SYSTEM_CALL_2 == SYSTEM_CALL_2_LITERAL


def test_call_2_schema_fixes_the_enum_of_memory_outcome_and_target(store, world):
    client = FakeClient(
        [
            call_1({world.n1: [world.home, world.car], world.n2: [world.chess]}),
            call_2((world.n1, "new_root", None), (world.n2, "new_root", None)),
        ]
    )

    run(store, world, client)

    system, message, schema = (client.calls[1][k] for k in ("system", "messages", "schema"))
    decision = schema["properties"]["decisions"]["items"]
    assert system == SYSTEM_CALL_2_LITERAL
    assert decision["properties"]["memory"]["enum"] == [str(world.n1), str(world.n2)]
    assert decision["properties"]["outcome"]["enum"] == list(OUTCOMES)
    shown = sorted([world.home, world.home_old, world.car, world.chess])
    assert decision["properties"]["target"]["enum"] == [str(i) for i in shown] + [""]
    assert decision["required"] == ["memory", "outcome", "target"]
    assert message[0]["role"] == "user"


# ------------------------------------------------------------------ regra 1


@pytest.mark.parametrize("outcome", ["merge", "supersede"])
def test_rule_1_refuses_an_older_memory_as_the_target_of_merge_and_supersede(store, world, outcome):
    result = refuse_n1(store, world, (outcome, world.home_old))

    assert_stays_pending(store, result, world.n1, "is not a head shown to this memory")


@pytest.mark.parametrize("outcome", ["merge", "supersede"])
def test_rule_1_refuses_a_candidate_not_shown_to_this_memory(store, world, outcome):
    # `chess` é candidato (foi mostrado na chamada 1 e a n2), mas a n1 não o recebeu.
    client = FakeClient(
        [
            call_1({world.n1: [world.home], world.n2: [world.chess]}),
            call_2((world.n1, outcome, world.chess), (world.n2, "new_root", None)),
        ]
    )

    result = run(store, world, client)

    assert_stays_pending(store, result, world.n1, "rule 1")
    assert store.get_head(world.chess) is not None  # nada mudou nele
    assert store.get_decision(world.n2).outcome == "new_root"


def test_rule_1_refuses_a_target_that_is_no_longer_a_head(store, world):
    def other_process_supersedes_home():
        _, (newer,) = add_event(store, [("The user moved to Recife.", "we moved to Recife")])
        store.record_supersede(
            newer, world.home, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT
        )

    client = ActingClient(
        [call_1({world.n1: [world.home], world.n2: []}), call_2((world.n1, "merge", world.home))],
        other_process_supersedes_home,
    )

    result = run(store, world, client)

    assert_stays_pending(store, result, world.n1, "rule 1: the merge target")
    assert "no longer a head" in result.refusals[0].rule


# ------------------------------------------------------------------ regra 2


def test_rule_2_refuses_a_current_head_as_the_target_of_a_branch(store, world):
    # D5: um `head` nunca é `previous`, mesmo mostrado como `CURRENT` a esta `memory`.
    result = refuse_n1(store, world, ("branch", world.home))

    assert_stays_pending(store, result, world.n1, "rule 2")


def test_rule_2_refuses_a_head_as_the_target_of_a_late_event(store, world):
    result = refuse_n1(store, world, ("late_event", world.car))

    assert_stays_pending(store, result, world.n1, "rule 2")


@pytest.mark.parametrize("outcome", ["branch", "late_event"])
def test_rule_2_refuses_a_depth_of_a_path_not_shown_to_this_memory(store, world, outcome):
    # `home_old` está nas `depths` do caminho de `home`; a n1 só recebeu `car`.
    result = refuse_n1(store, world, (outcome, world.home_old), related=[world.car])

    assert_stays_pending(store, result, world.n1, "rule 2")


def test_rule_2_refuses_a_target_that_is_not_in_the_memories_at_all(store, world):
    result = refuse_n1(store, world, ("branch", world.n2))

    assert_stays_pending(store, result, world.n1, "rule 2")


# ------------------------------------------------------------------ regra 3


def test_rule_3_refuses_new_root_with_a_target(store, world):
    result = refuse_n1(store, world, ("new_root", world.car))

    assert_stays_pending(store, result, world.n1, "rule 3: new_root with a target")


@pytest.mark.parametrize("outcome", ["merge", "supersede", "branch", "late_event"])
def test_rule_3_refuses_any_other_outcome_without_a_target(store, world, outcome):
    result = refuse_n1(store, world, (outcome, None))

    assert_stays_pending(store, result, world.n1, f"rule 3: {outcome} without a target")


# ------------------------------------------------- chamada 2: entradas por Nᵢ


def test_a_new_memory_without_a_decision_is_refused(store, world):
    client = FakeClient(
        [
            call_1({world.n1: [world.car], world.n2: [world.chess]}),
            call_2((world.n2, "new_root", None)),
        ]
    )

    result = run(store, world, client)

    assert_stays_pending(store, result, world.n1, "call 2 returned no decision")
    assert store.get_decision(world.n2).outcome == "new_root"


def test_a_new_memory_with_two_decisions_is_refused(store, world):
    client = FakeClient(
        [
            call_1({world.n1: [world.car], world.n2: []}),
            call_2((world.n1, "merge", world.car), (world.n1, "new_root", None)),
        ]
    )

    result = run(store, world, client)

    assert_stays_pending(store, result, world.n1, "call 2 returned more than one decision")


# ------------------------------------------------------------------ regra 4


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("merge", "merge"),
        ("merge", "supersede"),
        ("supersede", "merge"),
        ("supersede", "supersede"),
    ],
)
def test_rule_4_the_second_decision_on_the_same_head_is_refused(store, world, first, second):
    client = FakeClient(
        [
            call_1({world.n1: [world.car], world.n2: [world.car]}),
            call_2((world.n1, first, world.car), (world.n2, second, world.car)),
        ]
    )

    result = run(store, world, client)

    assert store.get_decision(world.n1).outcome == first
    assert_stays_pending(store, result, world.n2, "rule 4")
    assert sum(result.outcomes.values()) == 1


def test_rule_4_applies_in_the_order_of_the_ids_whatever_the_order_of_the_reply(store, world):
    client = FakeClient(
        [
            call_1({world.n1: [world.car], world.n2: [world.car]}),
            call_2((world.n2, "supersede", world.car), (world.n1, "supersede", world.car)),
        ]
    )

    result = run(store, world, client)

    assert store.get_decision(world.n1).outcome == "supersede"
    assert_stays_pending(store, result, world.n2, "rule 4")


def test_rule_4_does_not_count_a_decision_that_was_not_applied(store, world, monkeypatch):
    real = store.record_supersede

    def refuse_for_n1(new, head, **meta):
        if new == world.n1:
            raise StorageError("storage says no")
        real(new, head, **meta)

    monkeypatch.setattr(store, "record_supersede", refuse_for_n1)
    client = FakeClient(
        [
            call_1({world.n1: [world.car], world.n2: [world.car]}),
            call_2((world.n1, "supersede", world.car), (world.n2, "supersede", world.car)),
        ]
    )

    result = run(store, world, client)

    assert_stays_pending(store, result, world.n1, "rule 5")
    assert store.get_decision(world.n2).outcome == "supersede"  # o `head` ficou livre


# ------------------------------------------------------------------ regra 5


def test_rule_5_a_storage_refusal_leaves_the_memory_as_the_storage_left_it(store, world):
    def other_process_consolidates_n1():
        store.record_new_root(world.n1, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT)

    client = ActingClient(
        [call_1({world.n1: [world.car], world.n2: []}), call_2((world.n1, "merge", world.car))],
        other_process_consolidates_n1,
    )

    result = run(store, world, client)

    assert [r.memory_id for r in result.refusals] == [world.n1]
    assert "rule 5: the storage refused the merge" in result.refusals[0].rule
    assert "already consolidated" in result.refusals[0].rule
    assert store.get_decision(world.n1).outcome == "new_root"  # a do outro processo
    assert store.get_head(world.car) is not None  # o `merge` não foi gravado
    assert result.outcomes["merge"] == 0
