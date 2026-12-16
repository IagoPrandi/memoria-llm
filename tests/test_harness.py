"""*Harness* com conferência (PRD E7, §5.2, M7.2.3): `FakeClient` e um `Store` pequeno."""

import json
from dataclasses import dataclass

import pytest

from llm_memory.evaluation.answer import SYSTEM as READER_SYSTEM
from llm_memory.harness import (
    CHECK,
    LIST_LIMIT,
    MAX_CHECK_TURNS,
    MAX_TURNS,
    SEARCH_INSTRUCTIONS,
    SEARCH_TOOL,
    SYSTEM,
    TOOLS,
    Phase,
    answer,
)
from llm_memory.llm import FakeClient, LLMError, scripted_turn
from llm_memory.mcp_server import INSTRUCTIONS, READ_TOOL_DESCRIPTIONS
from llm_memory.read import list_heads, search_heads
from llm_memory.storage import Layout, Store

STAMP = "2026-12-13T00:00:00Z"
DECISION = {"linked_by": "ingestion", "model": "m", "decided_at": STAMP}
QUESTION = "Where did I live before?"
QUESTION_DATE = "2026/12/14"
CHECK_TEXT = (
    "Before I accept it, check your answer against the question. Does every part of it answer "
    "exactly what was asked, as stated by the memories or events you opened? Keep the ordinary "
    "meaning of the user's own words (a solo project is one the user leads; a kit used in a "
    'diorama is a kit; "last month" said recently is within the last month). If the '
    "information asked is not in what you opened, search further as the instructions say (the "
    "events, then `previous`, version after version). Change the answer only if an opened memory "
    "or event contradicts it or the fact asked is not there at all; do not turn a definite count "
    "into a range or a doubt. Then give only your final answer."
)


@dataclass(frozen=True)
class World:
    old: int  # das `depths`, substituída por `home`
    home: int  # `head` com `previous = old`
    merged: int
    isolated: int
    event: int  # liga `old`


@pytest.fixture
def store(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as opened:
        yield opened


@pytest.fixture
def world(store) -> World:
    event, (old,) = store.add_event_with_heads(
        "I live in Rio.", "2020", "chat", STAMP, [("Lives in Rio", "d", ["I live in Rio"], False)]
    )
    store.record_new_root(old, **DECISION)
    _, (home,) = store.add_event_with_heads(
        "Now I live in Lisbon.",
        None,
        None,
        STAMP,
        [("Lives in Lisbon", "d", ["I live in Lisbon"], False)],
    )
    store.record_supersede(home, old, **DECISION)
    _, (merged, isolated) = store.add_event_with_heads(
        "Lisbon is sunny. Rio was hot.",
        None,
        None,
        STAMP,
        [
            ("Likes sun", "d", ["Lisbon is sunny"], False),
            ("Rio was hot", "d", ["Rio was hot"], False),
        ],
    )
    store.record_merge(merged, home, **DECISION)
    store.record_late_event(isolated, old, **DECISION)
    return World(old, home, merged, isolated, event)


def ask(store, *turns):
    fake = FakeClient(turns)
    return fake, answer(fake, store, QUESTION, QUESTION_DATE)


def tool_results(fake, call_index):
    return fake.calls[call_index]["messages"][-1]["content"]


def open_memory_call(memory_id):
    return ("open_memory", {"id": memory_id})


def test_the_check_text_the_system_prompt_and_the_tools_are_the_specified_ones():
    assert CHECK == CHECK_TEXT
    assert (MAX_TURNS, MAX_CHECK_TURNS) == (6, 4)
    assert SYSTEM == READER_SYSTEM + "\n\n" + INSTRUCTIONS
    assert SYSTEM.endswith(INSTRUCTIONS) and "follow `previous`" in SYSTEM
    assert [tool["name"] for tool in TOOLS] == ["open_memory", "open_event"]  # sem `ingest_event`
    assert [tool["description"] for tool in TOOLS] == [
        READ_TOOL_DESCRIPTIONS["open_memory"],
        READ_TOOL_DESCRIPTIONS["open_event"],
    ]
    assert all(
        tool["input_schema"]["required"] == ["id"]
        and tool["input_schema"]["properties"]["id"] == {"type": "integer"}
        for tool in TOOLS
    )


def test_every_answer_is_checked_the_second_request_carries_the_answer_and_the_check(store, world):
    fake, result = ask(
        store,
        scripted_turn("In Rio.", tokens=(50, 5)),
        scripted_turn("In Lisbon.", tokens=(70, 7)),
    )

    assert (result.initial, result.final, result.limit) == ("In Rio.", "In Lisbon.", None)
    assert result.read == Phase(1, (), 50, 5)
    assert result.check == Phase(1, (), 70, 7)
    assert (result.input_tokens, result.output_tokens) == (120, 12)
    first, second = fake.calls
    assert first["system"] == second["system"] == SYSTEM
    assert first["tools"] == second["tools"] == TOOLS
    assert first["messages"] == [
        {
            "role": "user",
            "content": "Today is 2026/12/14.\n\nResult of list_heads:\n"
            + json.dumps(
                {
                    "heads": [
                        {
                            "id": world.home,
                            "title": "Lives in Lisbon",
                            "triggers": ["d", "d"],
                            "previous": world.old,
                        }
                    ]
                }
            )
            + "\n\nQuestion: Where did I live before?",
        }
    ]
    assert second["messages"] == [
        first["messages"][0],
        {"role": "assistant", "content": [{"type": "text", "text": "In Rio."}]},
        {"role": "user", "content": CHECK},
    ]


def test_the_first_message_leaves_the_triggers_out_when_asked(store, world):
    fake = FakeClient((scripted_turn("In Rio."), scripted_turn("In Rio.")))

    answer(fake, store, QUESTION, QUESTION_DATE, with_triggers=False)

    sent = fake.calls[0]["messages"][0]["content"]
    assert '"triggers"' not in sent
    assert json.dumps({"id": world.home, "title": "Lives in Lisbon", "previous": world.old}) in sent


def test_the_harness_reads_the_same_instructions_text_as_the_mcp_server(store, world):
    fake, _ = ask(store, scripted_turn("In Rio."), scripted_turn("In Rio."))

    assert fake.calls[0]["system"].endswith(INSTRUCTIONS)
    assert "`triggers`: a terse synthesis" in fake.calls[0]["system"]


def test_an_idk_answer_is_checked_too(store, world):
    fake, result = ask(store, scripted_turn("I don't know."), scripted_turn("I don't know."))

    assert len(fake.calls) == 2 and fake.calls[1]["messages"][-1]["content"] == CHECK
    assert (result.initial, result.final, result.limit) == ("I don't know.",) * 2 + (None,)


def test_tools_work_in_both_phases_and_each_phase_records_its_own_turns_and_calls(store, world):
    fake, result = ask(
        store,
        scripted_turn(
            "", tool_calls=[open_memory_call(world.home), ("open_event", {"id": world.event})]
        ),
        scripted_turn("Lisbon."),
        scripted_turn("", tool_calls=[open_memory_call(world.old)]),
        scripted_turn("Rio."),
    )

    assert (result.initial, result.final, result.limit) == ("Lisbon.", "Rio.", None)
    assert (result.read.turns, result.check.turns) == (2, 2)
    assert result.read.tool_calls == (("open_memory", world.home), ("open_event", world.event))
    assert result.check.tool_calls == (("open_memory", world.old),)
    first, second = tool_results(fake, 1)
    assert json.loads(first["content"])["title"] == "Lives in Lisbon" and "is_error" not in first
    assert json.loads(second["content"])["text"] == "I live in Rio."
    assert (first["tool_use_id"], second["tool_use_id"]) == ("toolu_1", "toolu_2")
    (checked,) = tool_results(fake, 3)
    assert json.loads(checked["content"])["title"] == "Lives in Rio"
    assert [m["role"] for m in fake.calls[3]["messages"]] == ["user"] + ["assistant", "user"] * 3
    assert fake.calls[3]["messages"][4]["content"] == CHECK
    assert (result.input_tokens, result.output_tokens) == (400, 40)


@pytest.mark.parametrize("phase", ["read", "check"])
@pytest.mark.parametrize(
    ("which", "reason"),
    [
        ("missing", "no memory with id 999"),
        ("merged", "was merged into"),
        ("isolated", "is isolated"),
    ],
)
def test_a_read_error_goes_back_as_an_error_result_and_the_loop_continues(
    store, world, phase, which, reason
):
    target = 999 if which == "missing" else getattr(world, which)
    failing = scripted_turn("", tool_calls=[open_memory_call(target)])
    script = [failing, scripted_turn("No."), scripted_turn("No.")]
    if phase == "check":
        script = [scripted_turn("No."), failing, scripted_turn("No.")]
    fake, result = ask(store, *script)

    (tool_result,) = tool_results(fake, 1 if phase == "read" else 2)
    assert tool_result["is_error"] is True and reason in tool_result["content"]
    assert result.limit is None and result.final == "No."


def test_an_unknown_event_is_an_error_result_too(store, world):
    fake, _ = ask(
        store,
        scripted_turn("", tool_calls=[("open_event", {"id": 999})]),
        scripted_turn("No."),
        scripted_turn("No."),
    )

    (tool_result,) = tool_results(fake, 1)
    assert tool_result["is_error"] is True and "no event with id 999" in tool_result["content"]


@pytest.mark.parametrize(
    ("call", "recorded"),
    [
        (("ingest_event", {"id": 1, "text": "x"}), ("ingest_event", 1)),
        (("open_memory", {"id": "1"}), ("open_memory", None)),
        (("open_memory", {}), ("open_memory", None)),
        (("open_memory", {"id": True}), ("open_memory", None)),
    ],
)
def test_a_wrong_tool_or_a_non_integer_id_is_an_error_result_and_never_runs(
    store, world, call, recorded
):
    fake, result = ask(
        store, scripted_turn("", tool_calls=[call]), scripted_turn("No."), scripted_turn("No.")
    )

    (tool_result,) = tool_results(fake, 1)
    assert tool_result["is_error"] is True
    assert result.read.tool_calls == (recorded,)


def test_the_read_limit_leaves_initial_and_final_empty_and_makes_no_seventh_call(store, world):
    loop = [scripted_turn("", tool_calls=[open_memory_call(world.home)]) for _ in range(MAX_TURNS)]
    fake = FakeClient(loop)  # só 6 itens: uma 7.ª chamada levantaria `AssertionError`

    result = answer(fake, store, QUESTION, QUESTION_DATE)

    assert len(fake.calls) == MAX_TURNS
    assert (result.initial, result.final, result.limit) == ("", "", "read")
    assert (result.read.turns, len(result.read.tool_calls)) == (6, 6)
    assert result.check == Phase(0, (), 0, 0)
    assert (result.input_tokens, result.output_tokens) == (600, 60)


def test_the_check_limit_leaves_final_empty_never_the_initial_answer(store, world):
    loop = [scripted_turn("", tool_calls=[open_memory_call(world.old)])] * MAX_CHECK_TURNS
    fake = FakeClient([scripted_turn("In Rio."), *loop])  # uma 5.ª chamada levantaria erro

    result = answer(fake, store, QUESTION, QUESTION_DATE)

    assert len(fake.calls) == 1 + MAX_CHECK_TURNS
    assert (result.initial, result.final, result.limit) == ("In Rio.", "", "check")
    assert result.read.turns == 1 and result.check.turns == MAX_CHECK_TURNS
    assert result.check.tool_calls == (("open_memory", world.old),) * MAX_CHECK_TURNS
    assert (result.input_tokens, result.output_tokens) == (500, 50)


def test_the_database_does_not_change_and_ingest_event_is_never_offered(store, world):
    before = list(store.db.conn.iterdump())
    fake, _ = ask(
        store,
        scripted_turn(
            "", tool_calls=[open_memory_call(world.home), ("ingest_event", {"text": "x"})]
        ),
        scripted_turn("Rio."),
        scripted_turn(
            "", tool_calls=[open_memory_call(world.merged), ("open_event", {"id": world.event})]
        ),
        scripted_turn("Rio."),
    )

    assert list(store.db.conn.iterdump()) == before
    assert all(
        [tool["name"] for tool in call["tools"]] == ["open_memory", "open_event"]
        for call in fake.calls
    )


def test_an_llm_error_rises_to_the_caller_in_either_phase(store, world):
    with pytest.raises(LLMError, match="scripted"):
        ask(store, LLMError("scripted"))
    with pytest.raises(LLMError, match="scripted"):
        ask(store, scripted_turn("Rio."), LLMError("scripted"))


# ------------------------------------------------------------------------ memória grande (E9)


def add_heads(store, total: int) -> None:
    store.add_event_with_heads(
        "x", None, None, STAMP, [(f"Topic {n} goldfish", "d", ["x"], False) for n in range(total)]
    )


def first_request(store, total: int):
    add_heads(store, total)
    fake = FakeClient((scripted_turn("No."), scripted_turn("No.")))
    answer(fake, store, QUESTION, QUESTION_DATE)
    return fake.calls[0]


def test_up_to_the_list_limit_the_request_is_the_one_of_e8(store):
    assert LIST_LIMIT == 150

    request = first_request(store, LIST_LIMIT)

    assert request["system"] == SYSTEM
    assert request["tools"] == TOOLS
    assert request["messages"][0]["content"] == (
        f"Today is {QUESTION_DATE}.\n\nResult of list_heads:\n"
        f"{json.dumps(list_heads(store), ensure_ascii=False)}\n\nQuestion: {QUESTION}"
    )


def test_above_the_list_limit_the_first_message_has_only_the_count_and_search_is_offered(store):
    request = first_request(store, LIST_LIMIT + 1)

    assert request["messages"][0]["content"] == (
        f"Today is {QUESTION_DATE}.\n\nThe memory has 151 heads.\n\nQuestion: {QUESTION}"
    )
    assert request["system"] == SYSTEM + "\n\n" + SEARCH_INSTRUCTIONS
    assert request["tools"] == [*TOOLS, SEARCH_TOOL]
    assert SEARCH_TOOL["input_schema"]["required"] == ["query"]
    assert SEARCH_TOOL["description"] == READ_TOOL_DESCRIPTIONS["search_heads"]


@pytest.mark.parametrize("with_triggers", [True, False])
def test_search_heads_in_the_harness_returns_the_entries_of_the_list_in_both_phases(
    store, with_triggers
):
    add_heads(store, LIST_LIMIT + 1)
    search = ("search_heads", {"query": "goldfish topic 7", "limit": 3})
    fake = FakeClient(
        [
            scripted_turn("", tool_calls=[search]),
            scripted_turn("No."),
            scripted_turn("", tool_calls=[search]),
            scripted_turn("No."),
        ]
    )

    result = answer(fake, store, QUESTION, QUESTION_DATE, with_triggers=with_triggers)

    expected = json.dumps(
        search_heads(store, "goldfish topic 7", 3, with_triggers=with_triggers), ensure_ascii=False
    )
    assert ('"triggers"' in expected) is with_triggers
    for index in (1, 3):
        (tool_result,) = tool_results(fake, index)
        assert tool_result["content"] == expected and "is_error" not in tool_result
    assert result.read.tool_calls == result.check.tool_calls == (("search_heads", None),)


@pytest.mark.parametrize(
    ("arguments", "reason"),
    [
        ({"query": "the and"}, "no valid term"),
        ({"query": "goldfish", "limit": 51}, "limit must be from 1 to 50"),
        ({"query": "goldfish", "limit": "5"}, "limit must be an integer"),
        ({"query": 7}, "query must be a string"),
        ({}, "query must be a string"),
    ],
)
def test_a_wrong_search_is_an_error_result_and_the_loop_continues(store, arguments, reason):
    add_heads(store, LIST_LIMIT + 1)
    fake = FakeClient(
        [
            scripted_turn("", tool_calls=[("search_heads", arguments)]),
            scripted_turn("No."),
            scripted_turn("No."),
        ]
    )

    result = answer(fake, store, QUESTION, QUESTION_DATE)

    (tool_result,) = tool_results(fake, 1)
    assert tool_result["is_error"] is True and reason in tool_result["content"]
    assert result.limit is None and result.final == "No."
