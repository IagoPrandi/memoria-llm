"""Servidor MCP (PRD E4, §5.5, M4.3): `Client` do SDK em memória, `FakeClient`, rede bloqueada."""

import dataclasses
import hashlib
import socket
import time

import anyio
import pytest
from mcp.client.client import Client

from llm_memory import __version__
from llm_memory.config import Config, ConfigError
from llm_memory.llm import NO_CREDENTIALS, FakeClient, LLMError, LLMReply
from llm_memory.mcp_server import (
    INSTRUCTIONS,
    MISSING_DATABASE,
    READ_TOOL_DESCRIPTIONS,
    build_server,
)
from llm_memory.read.reader import EVENT_FULL_LIMIT, EVENT_WINDOW
from llm_memory.storage import Layout, Store

pytestmark = pytest.mark.usefixtures("block_network")
LOOPBACK = ("127.0.0.1", "::1")

RECEIVED = "2026-12-13T00:00:00Z"
OLD = ("Ana lives in Rio.", ["Ana mora no Rio"])
NEW = ("Ana lives in Santos.", ["Ana mora em Santos"])
TEXT = "Ana mora em Santos agora."
LINK_2_TO_1 = {"links": [{"memory": "2", "related": ["1"]}]}
NO_TARGET = {"decisions": [{"memory": "2", "outcome": "supersede", "target": ""}]}
SUPERSEDE = {"decisions": [{"memory": "2", "outcome": "supersede", "target": "1"}]}
TOOLS = ["list_heads", "search_heads", "open_memory", "open_event", "ingest_event"]


@pytest.fixture(autouse=True)
def _loopback_allowed(block_network, monkeypatch):
    """O laço de eventos do `asyncio` no Windows liga dois `socket`s em `127.0.0.1`: só a rede de
    fora continua bloqueada (a fixture compartilhada recusa tudo)."""
    blocked = socket.socket.connect

    def connect(self, address):
        if isinstance(address, tuple) and address[0] in LOOPBACK:
            return socket.socket.__mro__[1].connect(self, address)
        return blocked(self, address)

    monkeypatch.setattr(socket.socket, "connect", connect)


@pytest.fixture
def config(tmp_path) -> Config:
    return Config(home=tmp_path / "dados")


def seed(config: Config, *memories: tuple[str, list[str]], root: bool = True) -> None:
    """Um `event` com as `memory` dadas, `new_root` (ou `pending` se `root` for falso)."""
    text = ". ".join(excerpt for _, excerpts in memories for excerpt in excerpts)
    with Store.open(Layout(config.home)) as store:
        _, ids = store.add_event_with_heads(
            text, "2026-12-01", "chat", RECEIVED, [(t, "d", e, False) for t, e in memories]
        )
        if root:
            for memory_id in ids:
                store.record_new_root(
                    memory_id, linked_by="ingestion", model="m", decided_at=RECEIVED
                )


def extraction(*memories: tuple[str, list[str]]) -> FakeClient:
    return FakeClient(
        [{"memories": [{"title": t, "description": t, "excerpts": e} for t, e in memories]}]
    )


def clients(*scripted: FakeClient):
    """Os clientes na ordem em que o servidor os cria: extração e `consolidation`."""
    remaining = iter(scripted)
    return lambda model: next(remaining)


def call(server, name: str, arguments: dict | None = None):
    async def go():
        async with Client(server) as client:
            return await client.call_tool(name, arguments or {})

    return anyio.run(go)


def error_text(result) -> str:
    assert result.is_error
    return result.content[0].text


def db_hash(config: Config) -> str:
    return hashlib.sha256(Layout(config.home).db_path.read_bytes()).hexdigest()


def decisions(config: Config) -> list[tuple[int, str, str]]:
    with Store.open(Layout(config.home)) as store:
        rows = store.db.conn.execute("SELECT memory_id, outcome, linked_by FROM decisions")
        return [tuple(row) for row in rows]


# ------------------------------------------------------------------------ catálogo


def test_the_server_lists_the_five_tools_with_input_and_output_schemas(config):
    server = build_server(config, clients())

    async def go():
        async with Client(server) as client:
            return client.server_info, client.instructions, (await client.list_tools()).tools

    info, instructions, tools = anyio.run(go)

    assert (info.name, info.version) == ("llm-memory", __version__)
    assert instructions == INSTRUCTIONS
    assert sorted(tool.name for tool in tools) == sorted(TOOLS)
    by_name = {tool.name: tool for tool in tools}
    assert by_name["open_memory"].input_schema["required"] == ["id"]
    assert by_name["search_heads"].input_schema["required"] == ["query"]
    assert by_name["search_heads"].input_schema["properties"]["limit"]["default"] == 20
    assert by_name["open_event"].input_schema["properties"]["id"]["type"] == "integer"
    assert by_name["ingest_event"].input_schema["required"] == ["text"]
    assert set(by_name["ingest_event"].input_schema["properties"]) == {
        "text",
        "occurred_at",
        "source",
    }
    assert all(tool.output_schema for tool in tools)


def test_a_client_receives_the_new_instructions_and_read_tool_descriptions(config):
    server = build_server(config, clients())

    async def go():
        async with Client(server) as client:
            return client.instructions, (await client.list_tools()).tools

    instructions, tools = anyio.run(go)
    listed = {tool.name: tool.description for tool in tools}

    assert {name: listed[name] for name in READ_TOOL_DESCRIPTIONS} == READ_TOOL_DESCRIPTIONS
    assert instructions.startswith("Long-term memory about the user, kept as chains of versions.")
    assert (
        "open it with open_memory before answering; it loads the memory, its excerpts and the "
        "full text and date of every event (conversation) it came from."
    ) in instructions
    assert (
        "list_heads gives the current memories (heads) by title and, for each, `triggers`: a "
        "terse synthesis of each passage the memory came from; titles and triggers help you "
        "choose, they are not the memory."
    ) in instructions
    assert "pick every memory whose title or triggers relate to the question" in instructions
    assert "never compute or guess an older value from the current one" in instructions
    assert instructions.endswith("To remember a conversation, call ingest_event with its text.")
    assert READ_TOOL_DESCRIPTIONS == {
        "list_heads": (
            "List every head memory as {id, title, triggers}, plus `previous` (id) when the head "
            "has older versions. For a large memory use search_heads instead."
        ),
        "search_heads": (
            "Search the head memories by words: returns up to `limit` heads (default 20, at most "
            "50) that best match the words of `query`, best first, as {id, title, triggers}, plus "
            "`previous` (id) when the head has older versions. It matches words, not meaning: "
            "search several times, with words of the question and with concrete names the answer "
            "may use."
        ),
        "open_memory": (
            "Open one memory: title, state, `previous` (id and title of the older version it "
            "replaced or branched from), its triggers (event id, description, whether the "
            "description is a paraphrase, and excerpts) and the "
            "date and text of each event it came from (cut around the excerpts when the event is "
            "long)."
        ),
        "open_event": (
            "Open one event whole: its full text, metadata and the readable memories it "
            "triggered. Use it when open_memory returned the event truncated."
        ),
    }


def test_the_instructions_explain_the_paraphrase_prefix_right_after_the_triggers_sentence():
    pointer = "Triggers only point to a memory: never answer from them"
    sentence = (
        "A trigger that starts with [paraphrase] has words that are not in the passage it came "
        "from: rely on it even less and open the memory."
    )

    assert sentence in INSTRUCTIONS
    assert INSTRUCTIONS.index(pointer) < INSTRUCTIONS.index(sentence)
    assert INSTRUCTIONS.index(sentence) < INSTRUCTIONS.index("For counts")


# ------------------------------------------------------------------------ leitura


def test_the_three_read_tools_return_structured_results(config):
    seed(config, OLD)
    seed(config, NEW, root=False)
    server = build_server(config, clients())

    heads = call(server, "list_heads")
    memory = call(server, "open_memory", {"id": 1})
    event = call(server, "open_event", {"id": 1})

    assert heads.structured_content == {
        "heads": [
            {"id": 1, "title": OLD[0], "triggers": ["d"]},
            {"id": 2, "title": NEW[0], "triggers": ["d"]},
        ]
    }  # `previous` fica de fora do `head` que não a tem
    assert memory.structured_content == {
        "id": 1,
        "title": OLD[0],
        "state": "head",
        "consolidated": True,
        "previous": None,
        "triggers": [{"event_id": 1, "description": "d", "paraphrase": False, "excerpts": OLD[1]}],
        "events": [{"id": 1, "date": "2026-12-01", "text": OLD[1][0], "truncated": False}],
    }
    assert event.structured_content == {
        "id": 1,
        "text": OLD[1][0],
        "occurred_at": "2026-12-01",
        "source": "chat",
        "siblings": [{"id": 1, "title": OLD[0]}],
    }
    assert not (heads.is_error or memory.is_error or event.is_error)


def test_the_read_tools_return_previous_previous_title_and_a_cut_long_event(config):
    seed(config, OLD)
    long_text = "needle " + "a" * EVENT_FULL_LIMIT
    with Store.open(Layout(config.home)) as store:
        _, (new_id,) = store.add_event_with_heads(
            long_text, None, None, RECEIVED, [(NEW[0], "d", ["needle"], False)]
        )
        store.record_supersede(new_id, 1, linked_by="ingestion", model="m", decided_at=RECEIVED)
    server = build_server(config, clients())

    heads = call(server, "list_heads")
    memory = call(server, "open_memory", {"id": new_id})
    event = call(server, "open_event", {"id": 2})

    assert heads.structured_content == {
        "heads": [{"id": new_id, "title": NEW[0], "triggers": ["d"], "previous": 1}]
    }
    content = memory.structured_content
    assert (content["previous"], content["previous_title"]) == (1, OLD[0])
    assert content["events"] == [
        {
            "id": 2,
            "date": None,
            "text": "needle " + "a" * (EVENT_WINDOW - 1) + "\n[…]",
            "truncated": True,
        }
    ]
    assert event.structured_content["text"] == long_text
    assert not (heads.is_error or memory.is_error or event.is_error)


def test_search_heads_returns_the_list_heads_entries_best_first_and_honours_the_limit(config):
    seed(config, ("Keeps goldfish", ["I keep goldfish"]), ("Plays chess", ["I play chess"]))
    seed(config, ("Keeps goldfish and guppies", ["goldfish and guppies"]))
    server = build_server(config, clients())

    found = call(server, "search_heads", {"query": "goldfish guppies"})
    one = call(server, "search_heads", {"query": "goldfish guppies", "limit": 1})

    assert found.structured_content == {
        "heads": [
            {"id": 3, "title": "Keeps goldfish and guppies", "triggers": ["d"]},
            {"id": 1, "title": "Keeps goldfish", "triggers": ["d"]},
        ]
    }
    assert [head["id"] for head in one.structured_content["heads"]] == [3]
    assert not (found.is_error or one.is_error)


def test_reading_never_changes_the_database_file(config):
    seed(config, OLD)
    server = build_server(config, clients())
    before = db_hash(config)

    for name, arguments in (
        ("list_heads", {}),
        ("open_memory", {"id": 1}),
        ("open_event", {"id": 1}),
    ):
        assert not call(server, name, arguments).is_error

    assert db_hash(config) == before


@pytest.mark.parametrize(
    ("name", "arguments"),
    [("list_heads", {}), ("open_memory", {"id": 1}), ("open_event", {"id": 1})],
)
def test_reading_without_a_database_says_to_ingest_first_and_creates_nothing(
    config, name, arguments
):
    result = call(build_server(config, clients()), name, arguments)

    assert error_text(result) == f"Error executing tool {name}: {MISSING_DATABASE}"
    assert not config.home.exists()


# ------------------------------------------------------------------------ `ingest_event`


def test_ingest_event_saves_extracts_and_consolidates_with_the_two_models(config, capfd):
    seed(config, OLD)
    models = []
    scripted = iter([extraction(NEW), FakeClient([LINK_2_TO_1, SUPERSEDE])])

    def factory(model):
        models.append(model)
        return next(scripted)

    result = call(
        build_server(config, factory),
        "ingest_event",
        {"text": TEXT, "occurred_at": "2026-12-13", "source": "chat"},
    )

    assert not result.is_error
    assert result.structured_content == {
        "event_id": 2,
        "memory_ids": [2],
        "discarded": 0,
        "outcomes": {"merge": 0, "supersede": 1, "branch": 0, "late_event": 0, "new_root": 0},
        "refusals": [],
        "llm_error": None,
        "pending": 0,
    }
    assert models == [config.extraction_model, config.consolidation_model]
    assert (2, "supersede", "ingestion") in decisions(config)
    captured = capfd.readouterr()
    assert captured.out == captured.err == ""


def test_ingest_event_creates_the_folder_and_the_database_like_ingest(config):
    result = call(
        build_server(config, clients(extraction(NEW), FakeClient([]))),
        "ingest_event",
        {"text": TEXT},
    )

    assert result.structured_content["event_id"] == 1
    assert result.structured_content["memory_ids"] == [1]
    assert Layout(config.home).db_path.is_file()


def test_a_consolidation_refusal_is_a_result_with_the_memory_left_pending(config):
    seed(config, OLD)
    server = build_server(config, clients(extraction(NEW), FakeClient([LINK_2_TO_1, NO_TARGET])))

    result = call(server, "ingest_event", {"text": TEXT})

    assert not result.is_error
    content = result.structured_content
    assert content["event_id"] == 2
    assert content["refusals"] == [{"memory_id": 2, "rule": "rule 3: supersede without a target"}]
    assert content["llm_error"] is None
    assert content["pending"] == 1


def test_a_consolidation_llm_error_is_a_result_with_the_memory_left_pending(config):
    seed(config, OLD)
    server = build_server(
        config, clients(extraction(NEW), FakeClient([LLMError("could not reach the API")]))
    )

    result = call(server, "ingest_event", {"text": TEXT})

    assert not result.is_error
    assert result.structured_content["llm_error"] == "could not reach the API"
    assert result.structured_content["refusals"] == []
    assert result.structured_content["pending"] == 1


# ------------------------------------------------------------------------ erros (§5.5)


def raising(error: BaseException):
    def factory(model):
        raise error

    return factory


def prepare(config, how: str):
    """O servidor, a ferramenta e os argumentos que provocam cada erro da §5.5."""
    seed(config, OLD)
    if how == "read":
        return build_server(config, clients()), "open_memory", {"id": 9}, "no memory with id 9"
    if how == "read_event":
        return build_server(config, clients()), "open_event", {"id": 9}, "no event with id 9"
    if how == "search":
        server = build_server(config, clients())
        return server, "search_heads", {"query": "the and"}, "the query has no valid term"
    if how == "search_limit":
        server = build_server(config, clients())
        return server, "search_heads", {"query": "Ana", "limit": 51}, "limit must be from 1 to 50"
    if how == "ingestion":
        server = build_server(config, clients())
        return server, "ingest_event", {"text": "   "}, None
    if how == "no_valid_memory":
        reply = {
            "memories": [
                {
                    "title": NEW[0],
                    "description": NEW[0],
                    "excerpts": ["Ana resolveu ir para Santos"],
                }
            ]
        }
        bad = FakeClient([reply] * 3)  # a extração tenta de novo duas vezes
        server = build_server(config, clients(bad, FakeClient([])))
        return server, "ingest_event", {"text": TEXT}, "no valid memory was extracted"
    if how == "llm":
        failing = FakeClient([LLMError(NO_CREDENTIALS)])
        server = build_server(config, clients(failing, FakeClient([])))
        return server, "ingest_event", {"text": TEXT}, NO_CREDENTIALS
    if how == "config":
        server = build_server(config, raising(ConfigError("LLM_MEMORY_HOME is not set")))
        return server, "ingest_event", {"text": TEXT}, "LLM_MEMORY_HOME is not set"
    raise AssertionError(how)


@pytest.mark.parametrize(
    "how",
    [
        "read",
        "read_event",
        "search",
        "search_limit",
        "ingestion",
        "no_valid_memory",
        "llm",
        "config",
    ],
)
def test_each_expected_error_reaches_the_client_as_a_tool_error_with_its_message(config, how):
    server, name, arguments, message = prepare(config, how)

    text = error_text(call(server, name, arguments))

    assert text.startswith(f"Error executing tool {name}: ")
    if message is not None:
        assert message in text
    assert len(text) > len(f"Error executing tool {name}: ")


def test_a_storage_error_reaches_the_client_with_its_message(tmp_path):
    blocked = tmp_path / "file"
    blocked.write_text("not a folder", encoding="utf-8")
    server = build_server(Config(home=blocked / "dados"), clients(extraction(NEW), FakeClient([])))

    text = error_text(call(server, "ingest_event", {"text": TEXT}))

    assert "cannot create the data folder" in text


def test_an_unexpected_exception_does_not_leak_its_message(config):
    server = build_server(config, raising(RuntimeError("secret detail")))

    assert error_text(call(server, "ingest_event", {"text": TEXT})) == (
        "Error executing tool ingest_event"
    )


# ------------------------------------------------------------------------ concorrência


class SlowExtraction(FakeClient):
    def __init__(self):
        super().__init__(
            [{"memories": [{"title": NEW[0], "description": NEW[0], "excerpts": NEW[1]}]}]
        )

    def complete_json(self, *, system, messages, schema):
        time.sleep(0.15)
        return super().complete_json(system=system, messages=messages, schema=schema)


class SlowLinks:
    """Liga cada `memory` do lote a nada (todas viram `new_root`), devagar."""

    def complete_json(self, *, system, messages, schema):
        time.sleep(0.15)
        ids = schema["properties"]["links"]["items"]["properties"]["memory"]["enum"]
        return LLMReply({"links": [{"memory": i, "related": []} for i in ids]}, 1, 1)


def test_two_simultaneous_ingest_events_never_duplicate_a_decision_nor_fail(config):
    # os clientes falsos se escolhem pelo modelo: os dois estágios precisam de nomes distintos
    config = dataclasses.replace(config, consolidation_model="modelo-consolidacao")
    seed(config, OLD)
    server = build_server(
        config,
        lambda model: SlowExtraction() if model == config.extraction_model else SlowLinks(),
    )
    results = []

    async def one(client):
        results.append(await client.call_tool("ingest_event", {"text": TEXT}))

    async def go():
        async with Client(server) as client, anyio.create_task_group() as group:
            group.start_soon(one, client)
            group.start_soon(one, client)

    anyio.run(go)

    assert [r.is_error for r in results] == [False, False]
    assert sorted(r.structured_content["event_id"] for r in results) == [2, 3]
    assert all(r.structured_content["pending"] == 0 for r in results)
    per_memory = [memory_id for memory_id, _, _ in decisions(config)]
    assert sorted(per_memory) == [1, 2, 3]  # uma decisão por `memory`, nenhuma repetida
