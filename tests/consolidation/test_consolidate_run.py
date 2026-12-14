"""Execução (PRD E3, M3.3.3; §5.6): `consolidate_event` e `consolidate_pending` (`FakeClient`)."""

import re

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
    root,
)

from llm_memory.consolidation.run import (
    Refusal,
    consolidate_event,
    consolidate_pending,
)
from llm_memory.llm import FakeClient, LLMError
from llm_memory.storage import Layout, StorageError, Store


def run(store, event, client):
    return consolidate_event(store, client, event, linked_by=LINKED_BY, model=MODEL, now=now)


def pending(store, client):
    return consolidate_pending(store, client, linked_by=LINKED_BY, model=MODEL, now=now)


def decision(store, memory_id):
    found = store.get_decision(memory_id)
    assert found is not None
    return (found.outcome, found.target_id, found.linked_by, found.model, found.decided_at)


# ------------------------------------------------- cada resultado fica gravado


def test_merge_is_recorded(store, world):
    client = FakeClient(
        [call_1({world.n1: [world.car], world.n2: []}), call_2((world.n1, "merge", world.car))]
    )

    result = run(store, world.event, client)

    assert decision(store, world.n1) == ("merge", world.car, LINKED_BY, MODEL, DECIDED_AT)
    assert store.get_memory(world.n1).merged_into == world.car
    assert world.event in [t.event_id for t in store.triggers_of(world.car)]
    assert result.outcomes == {
        "merge": 1,
        "supersede": 0,
        "branch": 0,
        "late_event": 0,
        "new_root": 1,
    }


def test_supersede_is_recorded(store, world):
    client = FakeClient(
        [call_1({world.n1: [world.car], world.n2: []}), call_2((world.n1, "supersede", world.car))]
    )

    result = run(store, world.event, client)

    assert decision(store, world.n1) == ("supersede", world.car, LINKED_BY, MODEL, DECIDED_AT)
    assert store.get_head(world.car) is None and store.get_memory(world.car) is not None
    head = store.get_head(world.n1)
    assert head.previous_id == world.car and head.consolidated
    assert result.outcomes["supersede"] == 1


def test_branch_is_recorded(store, world):
    client = FakeClient(
        [
            call_1({world.n1: [world.home], world.n2: []}),
            call_2((world.n1, "branch", world.home_old)),
        ]
    )

    result = run(store, world.event, client)

    assert decision(store, world.n1) == ("branch", world.home_old, LINKED_BY, MODEL, DECIDED_AT)
    head = store.get_head(world.n1)
    assert head.previous_id == world.home_old and head.consolidated
    assert store.get_head(world.home) is not None  # `branch` não tira nada da `surface`
    assert result.outcomes["branch"] == 1


def test_late_event_is_recorded(store, world):
    client = FakeClient(
        [
            call_1({world.n1: [world.home], world.n2: []}),
            call_2((world.n1, "late_event", world.home_old)),
        ]
    )

    result = run(store, world.event, client)

    assert decision(store, world.n1) == ("late_event", world.home_old, LINKED_BY, MODEL, DECIDED_AT)
    assert store.get_head(world.n1) is None and store.get_memory(world.n1).isolated
    assert result.outcomes["late_event"] == 1


def test_new_root_chosen_in_call_2_is_recorded(store, world):
    client = FakeClient(
        [call_1({world.n1: [world.car], world.n2: []}), call_2((world.n1, "new_root", None))]
    )

    result = run(store, world.event, client)

    assert decision(store, world.n1) == ("new_root", None, LINKED_BY, MODEL, DECIDED_AT)
    head = store.get_head(world.n1)
    assert head.previous_id is None and head.consolidated
    assert result.outcomes["new_root"] == 2  # n1 pela chamada 2, n2 sem relacionados


def test_all_five_outcomes_in_one_batch(store, world):
    event, ids = add_event(
        store,
        [
            ("Memory merge.", "x merge"),
            ("Memory supersede.", "x supersede"),
            ("Memory branch.", "x branch"),
            ("Memory late.", "x late"),
            ("Memory root.", "x root"),
        ],
    )
    m, s, b, late, r = ids
    client = FakeClient(
        [
            call_1({m: [world.car], s: [world.chess], b: [world.home], late: [world.home], r: []}),
            call_2(
                (m, "merge", world.car),
                (s, "supersede", world.chess),
                (b, "branch", world.home_old),
                (late, "late_event", world.home_old),
            ),
        ]
    )

    result = run(store, event, client)

    assert result.outcomes == dict.fromkeys(result.outcomes, 1)
    assert [decision(store, i)[0] for i in ids] == [
        "merge",
        "supersede",
        "branch",
        "late_event",
        "new_root",
    ]
    assert result.refusals == () and result.llm_error is None


# ------------------------------------------------------ chamadas evitadas


def test_without_candidates_everything_is_new_root_and_no_call_is_made(tmp_path):
    with Store.open(Layout(tmp_path / "vazio")) as store:
        event, ids = add_event(store, [("One.", "one"), ("Two.", "two")])
        client = FakeClient([])

        result = run(store, event, client)

        assert client.calls == [] and result.calls == 0
        assert [decision(store, i)[0] for i in ids] == ["new_root", "new_root"]
        assert result.outcomes["new_root"] == 2


def test_with_no_related_memory_only_call_1_happens(store, world):
    client = FakeClient([call_1({world.n1: [], world.n2: []})])

    result = run(store, world.event, client)

    assert len(client.calls) == 1 and result.calls == 1
    assert result.outcomes["new_root"] == 2
    assert (result.input_tokens, result.output_tokens) == (100, 10)


def test_call_2_only_carries_the_memories_with_related_heads(store, world):
    client = FakeClient(
        [call_1({world.n1: [], world.n2: [world.chess]}), call_2((world.n2, "merge", world.chess))]
    )

    result = run(store, world.event, client)

    message = client.calls[1]["messages"][0]["content"]
    assert f"NEW [{world.n2}]" in message and f"NEW [{world.n1}]" not in message
    enum = client.calls[1]["schema"]["properties"]["decisions"]["items"]["properties"]["memory"]
    assert enum["enum"] == [str(world.n2)]
    assert (result.calls, result.input_tokens, result.output_tokens) == (2, 200, 20)
    assert result.outcomes["new_root"] == 1 and result.outcomes["merge"] == 1


def test_an_event_without_pending_memories_makes_no_call(store, world):
    client = FakeClient([])

    result = run(store, 1, client)  # o `event` do `car`: já consolidado

    assert client.calls == [] and result.calls == 0
    assert sum(result.outcomes.values()) == 0 and not result.stopped


def test_an_unknown_event_is_a_storage_error(store, world):
    with pytest.raises(StorageError, match="event 999 does not exist"):
        run(store, 999, FakeClient([]))


def test_decided_at_defaults_to_utc_now_in_the_format_of_received_at(store, world):
    client = FakeClient([call_1({world.n1: [], world.n2: []})])

    consolidate_event(store, client, world.event, linked_by=LINKED_BY, model=MODEL)

    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", store.get_decision(world.n1).decided_at)


# ------------------------------------------------ chamada 1: recusas de ponta a ponta


@pytest.mark.parametrize(
    ("make_reply", "rule"),
    [
        (lambda w, ids: call_1({w.n2: []}), "call 1 returned no entry"),
        (
            lambda w, ids: {
                "links": [
                    *call_1({w.n1: [w.car], w.n2: []})["links"],
                    {"memory": str(w.n1), "related": []},
                ]
            },
            "call 1 returned more than one entry",
        ),
        (lambda w, ids: call_1({w.n1: [w.car, w.car], w.n2: []}), "call 1 listed the same id"),
        (lambda w, ids: call_1({w.n1: ids, w.n2: []}), "call 1 listed more than 5 ids"),
    ],
)
def test_each_call_1_check_refuses_only_that_memory(store, world, make_reply, rule):
    extra = [root(store, f"Extra {n}.", f"extra {n}") for n in range(3)]
    ids = [world.car, world.home, world.chess, *extra]
    client = FakeClient([make_reply(world, ids), call_2()])

    result = run(store, world.event, client)

    assert_stays_pending(store, result, world.n1, rule)
    assert store.get_decision(world.n2).outcome == "new_root"
    assert len(client.calls) == 1  # n1 recusada e n2 sem relacionados: a chamada 2 não acontece


# ------------------------------------------------------------- LLMError


def test_an_llm_error_in_call_1_leaves_everything_pending(store, world):
    client = FakeClient([LLMError("rate limit")])

    result = run(store, world.event, client)

    assert result.llm_error == "rate limit" and result.stopped
    assert (result.calls, result.input_tokens, result.output_tokens) == (0, 0, 0)
    assert store.pending_heads_of(world.event) == [world.n1, world.n2]
    assert store.get_decision(world.n1) is None and store.get_decision(world.n2) is None


def test_an_llm_error_in_call_2_applies_nothing_but_counts_call_1(store, world):
    client = FakeClient([call_1({world.n1: [world.car], world.n2: []}), LLMError("boom")])

    result = run(store, world.event, client)

    assert result.llm_error == "boom"
    assert (result.calls, result.input_tokens, result.output_tokens) == (1, 100, 10)
    assert store.pending_heads_of(world.event) == [world.n1, world.n2]
    assert store.get_decision(world.n2) is None  # nem a `new_root` sem relacionados


def test_an_error_that_is_not_an_llm_error_is_not_caught(store, world):
    with pytest.raises(AssertionError, match="FakeClient called"):
        run(store, world.event, FakeClient([]))


# ---------------------------------------------------- consolidate_pending


@pytest.fixture
def two_events(store, world):
    """`world.event` (n1, n2) e um `event` seguinte com `later`."""
    event2, (later,) = add_event(store, [("The user likes tea.", "I like tea")])
    return event2, later


def test_pending_goes_through_the_events_in_ascending_order(store, world, two_events):
    event2, later = two_events
    client = FakeClient([call_1({world.n1: [], world.n2: []}), call_1({later: []})])

    result = pending(store, client)

    assert [e.event_id for e in result.events] == [world.event, event2]
    assert f"[{world.n1}]" in client.calls[0]["messages"][0]["content"]
    second = client.calls[1]["messages"][0]["content"]
    assert f"[{later}] The user likes tea." in second
    assert f"[{world.n1}]" in second  # as do `event` anterior já são candidatas ao seguinte
    assert result.stopped_event is None and result.refusals == ()
    assert result.outcomes["new_root"] == 3
    assert (result.calls, result.input_tokens, result.output_tokens) == (2, 200, 20)
    assert store.pending_events() == []


def test_pending_without_pending_events_is_empty(store):
    result = pending(store, FakeClient([]))

    assert result.events == () and result.stopped_event is None
    assert (result.calls, result.input_tokens, result.output_tokens) == (0, 0, 0)
    assert sum(result.outcomes.values()) == 0


def test_pending_stops_at_the_first_event_with_a_refusal(store, world, two_events):
    event2, later = two_events
    client = FakeClient([call_1({world.n2: []})])  # falta n1: recusada; n2 sem relacionados

    result = pending(store, client)

    assert [e.event_id for e in result.events] == [world.event]
    assert result.stopped_event.event_id == world.event
    assert result.refusals == (Refusal(world.n1, "call 1 returned no entry for this memory"),)
    assert result.outcomes["new_root"] == 1  # o que foi aceito antes da recusa fica gravado
    assert store.pending_events() == [world.event, event2]  # o seguinte nem foi tentado
    assert len(client.calls) == 1


def test_pending_stops_at_the_first_llm_error_and_reports_it(store, world, two_events):
    event2, _ = two_events
    client = FakeClient([call_1({world.n1: [], world.n2: []}), LLMError("rate limit")])

    result = pending(store, client)

    assert [e.event_id for e in result.events] == [world.event, event2]
    assert result.stopped_event.event_id == event2
    assert result.stopped_event.llm_error == "rate limit"
    assert result.calls == 1 and result.outcomes["new_root"] == 2
    assert store.pending_events() == [event2]


def test_pending_stops_at_an_llm_error_in_the_first_event_and_leaves_the_rest(
    store, world, two_events
):
    event2, _ = two_events
    client = FakeClient([LLMError("rate limit")])  # uma segunda chamada falharia no `FakeClient`

    result = pending(store, client)

    assert [e.event_id for e in result.events] == [world.event]
    assert result.stopped_event.llm_error == "rate limit"
    assert store.pending_events() == [world.event, event2]


def test_the_refusals_of_an_event_come_by_ascending_memory_id(store, world):
    result = run(store, world.event, FakeClient([call_1({})]))

    assert result.refusals == (
        Refusal(world.n1, "call 1 returned no entry for this memory"),
        Refusal(world.n2, "call 1 returned no entry for this memory"),
    )


def test_pending_does_not_catch_other_exceptions(store, world):
    with pytest.raises(RuntimeError, match="queda"):
        pending(store, FakeClient([RuntimeError("queda")]))


# ---------------------------------------------------------------- retomada


class Crash(Exception):
    """A queda do processo no meio do lote."""


def crash_on_call(store, name, number, monkeypatch):
    real, calls = getattr(store, name), []

    def wrapper(*args, **kwargs):
        calls.append(args)
        if len(calls) == number:
            raise Crash
        return real(*args, **kwargs)

    monkeypatch.setattr(store, name, wrapper)


def test_resume_after_a_crash_applies_only_what_is_missing(store, world, monkeypatch):
    crash_on_call(store, "record_new_root", 2, monkeypatch)
    first = FakeClient([call_1({world.n1: [], world.n2: []})])

    with pytest.raises(Crash):
        pending(store, first)

    assert store.get_decision(world.n1) is not None  # a primeira aplicação foi gravada
    assert store.get_decision(world.n2) is None
    assert store.pending_heads_of(world.event) == [world.n2]
    monkeypatch.undo()

    second = FakeClient([call_1({world.n2: []})])
    result = pending(store, second)

    message = second.calls[0]["messages"][0]["content"]
    assert f"[{world.n2}]" in message and f"[{world.n1}]" not in message  # n1: irmã
    assert (result.calls, sum(result.outcomes.values())) == (1, 1)
    assert [store.get_decision(i).outcome for i in (world.n1, world.n2)] == ["new_root"] * 2
    decisions = store.db.conn.execute(
        "SELECT count(*) FROM decisions WHERE memory_id IN (?, ?)", (world.n1, world.n2)
    )
    assert decisions.fetchone() == (2,)


def test_resume_after_a_merge_no_longer_offers_the_merged_head(store, world, monkeypatch):
    crash_on_call(store, "record_new_root", 1, monkeypatch)
    first = FakeClient(
        [call_1({world.n1: [world.car], world.n2: []}), call_2((world.n1, "merge", world.car))]
    )

    with pytest.raises(Crash):
        pending(store, first)

    assert store.get_memory(world.n1).merged_into == world.car
    monkeypatch.undo()

    second = FakeClient([call_1({world.n2: []})])
    result = pending(store, second)

    message = second.calls[0]["messages"][0]["content"]
    # `car` ganhou o `trigger` do `event` no `merge`: deixou de ser candidato.
    assert f"[{world.car}]" not in message and f"[{world.chess}]" in message
    assert result.outcomes["new_root"] == 1 and result.outcomes["merge"] == 0
    assert store.get_decision(world.n1).outcome == "merge"
