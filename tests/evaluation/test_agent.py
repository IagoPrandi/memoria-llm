"""Agente da E5b (PRD E5b, §5.5, M5b.2.3): `FakeClient` roteirizado e um `Store` pequeno."""

import json
from dataclasses import dataclass

import pytest

from llm_memory.evaluation.agent import MAX_TURNS, SYSTEM, TOOLS, answer_with_agent
from llm_memory.evaluation.answer import SYSTEM as READER_SYSTEM
from llm_memory.evaluation.dataset import EvidenceTurn, Question
from llm_memory.llm import FakeClient, LLMError, scripted_turn
from llm_memory.mcp_server import INSTRUCTIONS, READ_TOOL_DESCRIPTIONS
from llm_memory.storage import Layout, Store

STAMP = "2026-12-13T00:00:00Z"
DECISION = {"linked_by": "ingestion", "model": "m", "decided_at": STAMP}
EXPECTED = "EXPECTED-ANSWER-MARKER"
EVIDENCE = "EVIDENCE-MARKER"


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
        "I live in Rio.", "2020", "chat", STAMP, [("Lives in Rio", ["I live in Rio"])]
    )
    store.record_new_root(old, **DECISION)
    _, (home,) = store.add_event_with_heads(
        "Now I live in Lisbon.", None, None, STAMP, [("Lives in Lisbon", ["I live in Lisbon"])]
    )
    store.record_supersede(home, old, **DECISION)
    _, (merged, isolated) = store.add_event_with_heads(
        "Lisbon is sunny. Rio was hot.",
        None,
        None,
        STAMP,
        [("Likes sun", ["Lisbon is sunny"]), ("Rio was hot", ["Rio was hot"])],
    )
    store.record_merge(merged, home, **DECISION)
    store.record_late_event(isolated, old, **DECISION)
    return World(old, home, merged, isolated, event)


QUESTION = Question(
    question_id="q1",
    question="Where did I live before?",
    answer=EXPECTED,
    question_date="2026/12/14",
    abstention=False,
    events=(),
    evidence=(EvidenceTurn("older", EVIDENCE),),
)


def ask(store, *turns):
    fake = FakeClient(turns)
    return fake, answer_with_agent(fake, store, QUESTION)


def tool_results(fake, call_index):
    return fake.calls[call_index]["messages"][-1]["content"]


def open_memory_call(memory_id):
    return ("open_memory", {"id": memory_id})


def test_the_system_prompt_and_the_tools_come_from_the_reader_and_the_server():
    assert SYSTEM == READER_SYSTEM + "\n\n" + INSTRUCTIONS
    assert SYSTEM.endswith(INSTRUCTIONS) and "follow `previous`" in SYSTEM
    assert [tool["name"] for tool in TOOLS] == ["open_memory", "open_event"]
    assert [tool["description"] for tool in TOOLS] == [
        READ_TOOL_DESCRIPTIONS["open_memory"],
        READ_TOOL_DESCRIPTIONS["open_event"],
    ]
    assert all(
        tool["input_schema"]["required"] == ["id"]
        and tool["input_schema"]["properties"]["id"] == {"type": "integer"}
        for tool in TOOLS
    )


def test_an_answer_without_tools_takes_one_turn_and_the_first_message_has_no_answer_nor_evidence(
    store, world
):
    fake, answer = ask(store, scripted_turn("In Rio.", tokens=(50, 5)))

    assert (answer.text, answer.turns, answer.tool_calls, answer.turn_limit) == (
        "In Rio.",
        1,
        (),
        False,
    )
    assert (answer.input_tokens, answer.output_tokens) == (50, 5)
    call = fake.calls[0]
    assert call["system"] == SYSTEM and call["tools"] == TOOLS
    assert call["messages"] == [
        {
            "role": "user",
            "content": "Today is 2026/12/14.\n\nResult of list_heads:\n"
            + json.dumps(
                {"heads": [{"id": world.home, "title": "Lives in Lisbon", "previous": world.old}]}
            )
            + "\n\nQuestion: Where did I live before?",
        }
    ]
    assert EXPECTED not in call["messages"][0]["content"]
    assert EVIDENCE not in call["messages"][0]["content"]


def test_one_tool_call_returns_its_json_result_to_the_model_in_a_single_user_message(store, world):
    fake, answer = ask(
        store,
        scripted_turn(
            "", tool_calls=[open_memory_call(world.home), ("open_event", {"id": world.event})]
        ),
        scripted_turn("Lisbon."),
    )

    assert (answer.text, answer.turns) == ("Lisbon.", 2)
    assert answer.tool_calls == (("open_memory", world.home), ("open_event", world.event))
    assert (answer.input_tokens, answer.output_tokens) == (200, 20)
    messages = fake.calls[1]["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    assert messages[1]["content"] == fake.calls[1]["messages"][1]["content"]
    first, second = messages[2]["content"]
    assert first["tool_use_id"] == "toolu_1" and second["tool_use_id"] == "toolu_2"
    assert json.loads(first["content"])["title"] == "Lives in Lisbon"
    assert "is_error" not in first
    assert json.loads(second["content"])["text"] == "I live in Rio."


def test_the_agent_follows_previous_in_two_hops(store, world):
    fake, answer = ask(
        store,
        scripted_turn("", tool_calls=[open_memory_call(world.home)]),
        scripted_turn("", tool_calls=[open_memory_call(world.old)]),
        scripted_turn("Rio."),
    )

    assert (answer.text, answer.turns) == ("Rio.", 3)
    assert answer.tool_calls == (("open_memory", world.home), ("open_memory", world.old))
    newest = json.loads(tool_results(fake, 1)[0]["content"])
    oldest = json.loads(tool_results(fake, 2)[0]["content"])
    assert (newest["previous"], newest["previous_title"]) == (world.old, "Lives in Rio")
    assert [event["text"] for event in newest["events"]][0] == "Now I live in Lisbon."
    assert oldest["title"] == "Lives in Rio"
    assert oldest["events"] == [
        {"id": world.event, "date": "2020", "text": "I live in Rio.", "truncated": False}
    ]


@pytest.mark.parametrize(
    ("which", "reason"),
    [
        ("missing", "no memory with id 999"),
        ("merged", "was merged into"),
        ("isolated", "is isolated"),
    ],
)
def test_a_read_error_goes_back_as_an_error_result_and_the_loop_continues(
    store, world, which, reason
):
    target = 999 if which == "missing" else getattr(world, which)
    fake, answer = ask(
        store,
        scripted_turn("", tool_calls=[open_memory_call(target)]),
        scripted_turn("I don't know."),
    )

    (result,) = tool_results(fake, 1)
    assert result["is_error"] is True and reason in result["content"]
    assert (answer.text, answer.turns, answer.turn_limit) == ("I don't know.", 2, False)


def test_an_unknown_event_is_an_error_result_too(store, world):
    fake, _ = ask(
        store,
        scripted_turn("", tool_calls=[("open_event", {"id": 999})]),
        scripted_turn("No."),
    )

    (result,) = tool_results(fake, 1)
    assert result["is_error"] is True and "no event with id 999" in result["content"]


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
    fake, answer = ask(store, scripted_turn("", tool_calls=[call]), scripted_turn("No."))

    (result,) = tool_results(fake, 1)
    assert result["is_error"] is True
    assert answer.tool_calls == (recorded,)


def test_the_seventh_turn_never_happens(store, world):
    loop = [scripted_turn("", tool_calls=[open_memory_call(world.home)]) for _ in range(MAX_TURNS)]
    fake = FakeClient(loop)  # só 6 itens: uma 7.ª chamada levantaria `AssertionError`

    answer = answer_with_agent(fake, store, QUESTION)

    assert MAX_TURNS == 6 and len(fake.calls) == 6
    assert (answer.text, answer.turns, answer.turn_limit) == ("", 6, True)
    assert len(answer.tool_calls) == 6
    assert (answer.input_tokens, answer.output_tokens) == (600, 60)


def test_the_database_does_not_change_while_the_agent_answers(store, world):
    before = list(store.db.conn.iterdump())
    ask(
        store,
        scripted_turn(
            "", tool_calls=[open_memory_call(world.home), ("ingest_event", {"text": "x"})]
        ),
        scripted_turn(
            "", tool_calls=[open_memory_call(world.merged), ("open_event", {"id": world.event})]
        ),
        scripted_turn("Rio."),
    )

    assert list(store.db.conn.iterdump()) == before


def test_an_llm_error_rises_to_the_caller(store, world):
    with pytest.raises(LLMError, match="scripted"):
        ask(store, LLMError("scripted"))
