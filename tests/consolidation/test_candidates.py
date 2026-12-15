"""Passo 1 (PRD E3, M3.3.1): o lote, os candidatos sem `siblings` e a chamada 1."""

import time

import pytest
from support import DECIDED_AT, LINKED_BY, MODEL, add_event, call_1, root

from llm_memory.consolidation.candidates import (
    K_PER_NODE,
    MAX_CANDIDATES,
    SEARCH_THRESHOLD,
    SYSTEM_CALL_1,
    Node,
    Usage,
    ask,
    call_1_message,
    call_1_schema,
    find_candidates,
    load_batch,
    load_node,
    select_related,
)
from llm_memory.llm import FakeClient
from llm_memory.storage import StorageError

SYSTEM_CALL_1_LITERAL = """\
You maintain a long-term memory of facts about a user. Each memory is a short English sentence with the literal excerpts that justify it.
Below are NEW memories, just extracted from one event, and the titles of the EXISTING current memories.
For each new memory, list the existing memories about the same subject: the same fact, another value of it (older or newer), or something the new memory continues, details or depends on. Do not list memories that only share a broad topic.
Existing memories marked (same title) have exactly the title of a new memory.
List at most 5, most related first; an empty list when none is related."""  # noqa: E501


def test_the_system_prompt_of_call_1_is_the_measured_one():
    assert SYSTEM_CALL_1 == SYSTEM_CALL_1_LITERAL


def test_the_batch_is_the_pending_heads_of_the_event_with_their_excerpts(store, world):
    assert load_batch(store, world.event) == [
        Node(world.n1, "The user now drives a Toyota Corolla.", ("I now drive a Toyota Corolla",)),
        Node(world.n2, "The user started learning Python.", ("I started learning Python",)),
    ]


def test_load_node_reads_a_head_and_a_depth_memory_and_joins_all_triggers(store, world):
    store.record_merge(world.n1, world.car, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT)

    assert load_node(store, world.home_old).title == "The user lives in Rio."
    merged = load_node(store, world.car)
    assert merged.excerpts == ("my Honda Civic", "I now drive a Toyota Corolla")


def test_load_node_of_an_unknown_id_is_a_storage_error(store):
    with pytest.raises(StorageError, match="999 is neither a head nor a memory"):
        load_node(store, 999)


def test_candidates_are_the_consolidated_heads_only(store, world):
    candidates = find_candidates(store, load_batch(store, world.event))

    # `home_old` (depths) e as `memory` novas (`pending`) ficam de fora.
    assert candidates == [
        (world.car, "The user drives a Honda Civic."),
        (world.home, "The user moved to Santos."),
        (world.chess, "The user plays chess."),
    ]


def test_a_sibling_already_consolidated_is_not_a_candidate(store, world):
    store.record_new_root(
        world.n1, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT
    )  # irmã de n2, do mesmo `event`

    batch = load_batch(store, world.event)

    assert [node.id for node in batch] == [world.n2]
    assert world.n1 not in [id_ for id_, _ in find_candidates(store, batch)]


def test_a_head_that_received_a_merge_of_the_batch_stops_being_a_candidate(store, world):
    store.record_merge(
        world.n1, world.car, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT
    )  # `car` copiou o `trigger` do `event` do lote

    candidates = find_candidates(store, load_batch(store, world.event))

    assert [id_ for id_, _ in candidates] == [world.home, world.chess]


def test_a_head_that_received_a_merge_from_another_event_is_still_a_candidate(store, world):
    _, (other,) = add_event(store, [("The user drives a Civic.", "my Civic")])
    store.record_merge(other, world.car, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT)

    candidates = find_candidates(store, load_batch(store, world.event))

    assert world.car in [id_ for id_, _ in candidates]


def bulk_heads(store, memories):
    """`(title, excerpt)` -> `head`s consolidados, de um só `event`; devolve os `id`s."""
    _, ids = store.add_event_with_heads(
        ". ".join(excerpt for _, excerpt in memories),
        None,
        None,
        "2026-12-13T00:00:00Z",
        [(title, f"about {title}", [excerpt], False) for title, excerpt in memories],
    )
    store.db.conn.execute(
        f"UPDATE heads SET consolidated = 1 WHERE id IN ({','.join(map(str, ids))})"
    )
    return ids


def fillers(count, start=0):
    return [(f"Gadget{i} widget.", f"gadget{i} widget") for i in range(start, start + count)]


def test_up_to_the_threshold_every_eligible_head_is_a_candidate_even_if_unrelated(store, world):
    bulk_heads(store, fillers(SEARCH_THRESHOLD - 3))  # com os 3 da `world`: exatamente o limiar
    batch = load_batch(store, world.event)

    candidates = find_candidates(store, batch)

    assert len(candidates) == SEARCH_THRESHOLD
    assert candidates == store.consolidated_heads()


def test_above_the_threshold_each_new_memory_gets_at_most_k_per_node_by_bm25(store):
    event, _ = add_event(
        store, [("Toyota Corolla.", "toyota corolla"), ("Quantum zebra.", "zebra quantum")]
    )
    toyotas = bulk_heads(store, [(f"Toyota Corolla {i}.", "toyota corolla") for i in range(30)])
    zebras = bulk_heads(store, [(f"Zebra quantum {i}.", "zebra quantum") for i in range(3)])
    bulk_heads(store, fillers(SEARCH_THRESHOLD))

    ids = [id_ for id_, _ in find_candidates(store, load_batch(store, event))]

    # 20 dos 30 Toyota (o limite da primeira) mais os 3 Zebra (a segunda): a união por lote.
    assert len(ids) == K_PER_NODE + len(zebras)
    assert set(zebras) <= set(ids)
    assert set(ids) - set(zebras) <= set(toyotas)
    assert ids == sorted(ids)


def test_a_head_with_the_same_title_enters_even_if_the_search_does_not_return_it(store):
    event, (new,) = add_event(store, [("The user started learning Python.", "learning python")])
    close = [("Python learning started", "the user started learning python") for _ in range(25)]
    bulk_heads(store, close)
    bulk_heads(store, fillers(SEARCH_THRESHOLD))
    long_text = "learning python " + " ".join(f"word{i}" for i in range(80))
    (same,) = bulk_heads(store, [("The user started learning Python.", long_text)])
    batch = load_batch(store, event)

    ids = [id_ for id_, _ in find_candidates(store, batch)]

    assert same in ids
    assert len(ids) == K_PER_NODE + 1


def test_above_the_threshold_the_siblings_of_the_batch_stay_out(store):
    event, (a, b) = add_event(
        store,
        [
            ("The user started learning Python.", "learning python"),
            ("The user learns Python every day.", "learning python every day"),
        ],
    )
    store.record_new_root(b, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT)
    bulk_heads(store, fillers(SEARCH_THRESHOLD))
    bulk_heads(store, [("The user likes Python.", "python learning")])
    batch = load_batch(store, event)

    ids = [id_ for id_, _ in find_candidates(store, batch)]

    assert [node.id for node in batch] == [a]
    assert b not in ids
    assert len(ids) == 1


def test_above_the_threshold_without_any_result_the_candidates_are_empty(store):
    event, _ = add_event(store, [("Quantum zebra.", "zebra quantum"), ("Go on.", "so it is")])
    bulk_heads(store, fillers(SEARCH_THRESHOLD + 1))

    assert find_candidates(store, load_batch(store, event)) == []


@pytest.mark.slow
def test_the_search_over_5000_heads_takes_at_most_one_second(store):
    event, _ = add_event(store, [("The user drives a Toyota Corolla.", "toyota corolla")])
    memories = [(f"Hobby{i} number{i}.", f"hobby{i} topic{i % 50}") for i in range(5000)]
    memories[2500] = ("Toyota car.", "toyota")
    ids = bulk_heads(store, memories)
    batch = load_batch(store, event)

    started = time.perf_counter()
    candidates = find_candidates(store, batch)
    elapsed = time.perf_counter() - started

    assert [id_ for id_, _ in candidates] == [ids[2500]]
    assert elapsed <= 1.0


def test_call_1_message_lists_the_batch_and_the_titles_marking_the_same_title(store, world):
    _, (same,) = add_event(store, [("The user started learning Python.", "Python again")])
    store.record_new_root(same, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT)
    batch = load_batch(store, world.event)

    message = call_1_message(batch, find_candidates(store, batch))

    assert message == (
        "NEW memories:\n"
        f"[{world.n1}] The user now drives a Toyota Corolla.\n"
        "    excerpts: I now drive a Toyota Corolla\n"
        f"[{world.n2}] The user started learning Python.\n"
        "    excerpts: I started learning Python\n"
        "\nEXISTING current memories:\n"
        f"[{world.car}] The user drives a Honda Civic.\n"
        f"[{world.home}] The user moved to Santos.\n"
        f"[{world.chess}] The user plays chess.\n"
        f"[{same}] The user started learning Python. (same title)\n"
        "\nUse the numbers in brackets as ids."
    )


def test_call_1_schema_fixes_the_enum_of_the_batch_and_of_the_candidates(store, world):
    batch = load_batch(store, world.event)
    candidates = find_candidates(store, batch)

    schema = call_1_schema(batch, candidates)

    link = schema["properties"]["links"]["items"]
    assert link["properties"]["memory"]["enum"] == [str(world.n1), str(world.n2)]
    assert link["properties"]["related"]["items"]["enum"] == [
        str(world.car),
        str(world.home),
        str(world.chess),
    ]
    assert link["required"] == ["memory", "related"]


def test_ask_sums_calls_and_tokens_of_the_replies():
    client = FakeClient([{"a": 1}, {"b": 2}])
    usage = Usage()

    assert ask(client, usage, "sys", "msg", {"type": "object"}) == {"a": 1}
    ask(client, usage, "sys", "msg", {"type": "object"})

    assert (usage.calls, usage.input_tokens, usage.output_tokens) == (2, 200, 20)
    assert client.calls[0]["messages"] == [{"role": "user", "content": "msg"}]


def test_select_related_returns_the_ids_per_new_memory_and_an_empty_list_is_valid(store, world):
    batch = load_batch(store, world.event)
    candidates = find_candidates(store, batch)
    client = FakeClient([call_1({world.n1: [world.car, world.home], world.n2: []})])

    related, refused = select_related(client, Usage(), batch, candidates)

    assert related == {world.n1: (world.car, world.home), world.n2: ()}
    assert refused == {}
    assert client.calls[0]["system"] == SYSTEM_CALL_1_LITERAL


def test_select_related_refuses_only_the_new_memory_with_a_missing_entry(store, world):
    batch = load_batch(store, world.event)
    client = FakeClient([call_1({world.n1: [world.car]})])

    related, refused = select_related(client, Usage(), batch, find_candidates(store, batch))

    assert related == {world.n1: (world.car,)}
    assert refused == {world.n2: "call 1 returned no entry for this memory"}


def test_select_related_refuses_a_repeated_entry(store, world):
    batch = load_batch(store, world.event)
    reply = call_1({world.n1: [world.car], world.n2: []})
    reply["links"].append({"memory": str(world.n1), "related": [str(world.home)]})
    client = FakeClient([reply])

    related, refused = select_related(client, Usage(), batch, find_candidates(store, batch))

    assert related == {world.n2: ()}
    assert refused == {world.n1: "call 1 returned more than one entry for this memory"}


def test_select_related_refuses_a_repeated_id_in_the_list(store, world):
    batch = load_batch(store, world.event)
    client = FakeClient([call_1({world.n1: [world.car, world.car], world.n2: []})])

    related, refused = select_related(client, Usage(), batch, find_candidates(store, batch))

    assert related == {world.n2: ()}
    assert refused == {world.n1: "call 1 listed the same id more than once for this memory"}


def test_select_related_refuses_more_than_five_ids_and_never_truncates(store, world):
    extra = [root(store, f"Extra {n}.", f"extra {n}") for n in range(3)]
    batch = load_batch(store, world.event)
    candidates = find_candidates(store, batch)
    assert len(candidates) == 6
    six = [id_ for id_, _ in candidates]
    five = six[:MAX_CANDIDATES]
    client = FakeClient([call_1({world.n1: six, world.n2: five})])

    related, refused = select_related(client, Usage(), batch, candidates)

    assert related == {world.n2: tuple(five)}  # exatamente cinco é válido
    assert refused == {world.n1: "call 1 listed more than 5 ids for this memory"}
    assert set(extra) <= set(six)
