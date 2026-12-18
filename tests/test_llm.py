"""Cliente LLM (PRD E2, §5.4): `AnthropicClient` com transporte falso e `FakeClient`."""

import json
import socket

import anthropic
import httpx2
import pytest

from llm_memory.llm import (
    DEFAULT_EFFORT,
    MAX_TOKENS,
    NO_CREDENTIALS,
    AnthropicClient,
    FakeClient,
    LLMError,
    LLMRateLimitError,
    LLMReply,
    ToolCall,
    ToolTurn,
    scripted_turn,
)

pytestmark = pytest.mark.usefixtures("block_network")

FAKE_KEY = "sk-ant-fake-key-must-not-appear"
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["items"],
    "properties": {"items": {"type": "array", "items": {"type": "string"}}},
}
MESSAGES = [{"role": "user", "content": "hello"}]


@pytest.fixture(autouse=True)
def _fake_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)


def message_body(text="", *, stop_reason="end_turn", blocks=None):
    content = blocks if blocks is not None else [{"type": "text", "text": text}]
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "m",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 7, "output_tokens": 3},
    }


def make_client(handler, model="the-model", retries=0, **options):
    transport = httpx2.MockTransport(handler)
    sdk = anthropic.Anthropic(
        max_retries=retries, http_client=anthropic.DefaultHttpxClient(transport=transport)
    )
    return AnthropicClient(model, client=sdk, **options)


def reply_with(body, status=200):
    return make_client(lambda request: httpx2.Response(status, json=body))


def test_the_network_is_blocked():
    with pytest.raises(RuntimeError, match="network access is blocked"):
        socket.create_connection(("127.0.0.1", 9))
    with pytest.raises(RuntimeError, match="network access is blocked"):
        socket.socket().connect(("127.0.0.1", 9))


def test_request_carries_model_schema_and_effort():
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx2.Response(200, json=message_body('{"items": ["a"]}'))

    reply = make_client(handler).complete_json(system="sys", messages=MESSAGES, schema=SCHEMA)

    body = seen[0]
    assert body["model"] == "the-model"
    assert body["max_tokens"] == MAX_TOKENS == 16_000
    assert body["system"] == "sys"
    assert body["messages"] == MESSAGES
    assert body["output_config"] == {
        "effort": "low",
        "format": {"type": "json_schema", "schema": SCHEMA},
    }
    assert reply == LLMReply({"items": ["a"]}, input_tokens=7, output_tokens=3)


def test_a_call_can_set_max_tokens_and_the_fake_records_it_only_then():
    seen = []

    def handler(request):
        seen.append(json.loads(request.content)["max_tokens"])
        return httpx2.Response(200, json=message_body('{"items": []}'))

    client = make_client(handler)
    client.complete_json(system="s", messages=MESSAGES, schema=SCHEMA, max_tokens=500)
    client.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)
    fake = FakeClient([{"items": []}, {"items": []}])
    fake.complete_json(system="s", messages=MESSAGES, schema=SCHEMA, max_tokens=500)
    fake.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)

    assert seen == [500, MAX_TOKENS]
    assert fake.calls[0]["max_tokens"] == 500
    assert "max_tokens" not in fake.calls[1]


def test_the_effort_goes_to_output_config_and_the_default_stays_low():
    seen = []

    def handler(request):
        seen.append(json.loads(request.content)["output_config"])
        return httpx2.Response(200, json=message_body('{"items": []}'))

    make_client(handler, effort="high").complete_json(system="s", messages=MESSAGES, schema=SCHEMA)
    make_client(handler).complete_json(system="s", messages=MESSAGES, schema=SCHEMA)

    assert DEFAULT_EFFORT == "low"
    assert [config["effort"] for config in seen] == ["high", "low"]
    assert all(config["format"] == {"type": "json_schema", "schema": SCHEMA} for config in seen)


def test_the_default_client_is_built_from_the_environment():
    client = AnthropicClient("m")

    assert client._client.max_retries == 2
    assert client._client.api_key == FAKE_KEY


@pytest.mark.parametrize("reason", ["refusal", "max_tokens"])
def test_a_stop_reason_other_than_end_turn_is_an_llm_error(reason):
    client = reply_with(message_body('{"items": []}', stop_reason=reason))

    with pytest.raises(LLMError, match=f"stop_reason is {reason}"):
        client.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)


def test_a_reply_without_a_text_block_is_an_llm_error():
    client = reply_with(message_body(blocks=[]))

    with pytest.raises(LLMError, match="no text block"):
        client.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)


def test_invalid_json_is_an_llm_error():
    client = reply_with(message_body("not json at all"))

    with pytest.raises(LLMError, match="not valid JSON"):
        client.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)


@pytest.mark.parametrize(
    "text",
    [
        "[]",
        "{}",
        '{"items": ["a"], "extra": 1}',
        '{"items": "a"}',
        '{"items": [1]}',
    ],
)
def test_json_outside_the_schema_is_an_llm_error(text):
    client = reply_with(message_body(text))

    with pytest.raises(LLMError, match="does not match the requested schema"):
        client.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)


ENUM_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["id"],
    "properties": {"id": {"type": "string", "enum": ["1", "2", ""]}},
}


@pytest.mark.parametrize("text", ['{"id": "1"}', '{"id": "2"}', '{"id": ""}'])
def test_a_value_inside_the_enum_is_accepted(text):
    client = reply_with(message_body(text))

    reply = client.complete_json(system="s", messages=MESSAGES, schema=ENUM_SCHEMA)

    assert reply.data == json.loads(text)


@pytest.mark.parametrize("text", ['{"id": "3"}', '{"id": "[1]"}', '{"id": " 1"}', '{"id": 1}'])
def test_a_value_outside_the_enum_is_an_llm_error(text):
    client = reply_with(message_body(text))

    with pytest.raises(LLMError, match="does not match the requested schema"):
        client.complete_json(system="s", messages=MESSAGES, schema=ENUM_SCHEMA)


def test_an_enum_inside_an_array_is_checked_for_every_item():
    schema = {
        "type": "object",
        "required": ["ids"],
        "properties": {"ids": {"type": "array", "items": {"type": "string", "enum": ["a", "b"]}}},
    }

    ok = reply_with(message_body('{"ids": ["a", "b"]}'))
    bad = reply_with(message_body('{"ids": ["a", "c"]}'))

    assert ok.complete_json(system="s", messages=MESSAGES, schema=schema).data == {
        "ids": ["a", "b"]
    }
    with pytest.raises(LLMError, match="does not match the requested schema"):
        bad.complete_json(system="s", messages=MESSAGES, schema=schema)


def test_an_unsupported_schema_type_is_a_programming_error():
    client = reply_with(message_body("1"))

    with pytest.raises(ValueError, match="unsupported schema type"):
        client.complete_json(system="s", messages=MESSAGES, schema={"type": "number"})


@pytest.mark.parametrize(
    ("status", "message"),
    [
        (401, "no valid Anthropic credentials: set ANTHROPIC_API_KEY or run ant auth login"),
        (429, "Anthropic API rate limit reached; try again later"),
        (500, "Anthropic API returned HTTP status 500"),
        (400, "Anthropic API returned HTTP status 400"),
    ],
)
def test_sdk_status_errors_become_short_llm_errors_without_the_key(status, message):
    body = {"type": "error", "error": {"type": "x", "message": f"echo {FAKE_KEY}"}}
    client = reply_with(body, status=status)

    with pytest.raises(LLMError) as error:
        client.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)

    assert str(error.value) == message
    assert FAKE_KEY not in str(error.value)
    assert FAKE_KEY not in repr(error.value)


def test_a_connection_error_becomes_an_llm_error_without_the_key():
    def handler(request):
        raise httpx2.ConnectError(f"boom {FAKE_KEY}", request=request)

    with pytest.raises(LLMError) as error:
        make_client(handler).complete_json(system="s", messages=MESSAGES, schema=SCHEMA)

    assert str(error.value) == "could not reach the Anthropic API (connection error)"
    assert FAKE_KEY not in str(error.value)


def test_a_timeout_is_a_connection_error():
    def handler(request):
        raise httpx2.ReadTimeout("slow", request=request)

    with pytest.raises(LLMError, match="could not reach"):
        make_client(handler).complete_json(system="s", messages=MESSAGES, schema=SCHEMA)


def test_the_sdk_retries_a_rate_limit_twice_before_failing():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx2.Response(429, json={"type": "error", "error": {"type": "r", "message": "x"}})

    client = make_client(handler, retries=2)

    with pytest.raises(LLMError, match="rate limit"):
        client.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)

    assert len(calls) == 3


@pytest.mark.parametrize(
    ("headers", "expected"),
    [
        ({"retry-after": "7"}, 7.0),
        ({"retry-after": "2.5"}, 2.5),
        ({}, None),
        ({"retry-after": "Wed, 21 Oct 2026 07:28:00 GMT"}, None),
        ({"retry-after": "-3"}, None),
    ],
)
def test_a_rate_limit_carries_the_retry_after_seconds(headers, expected):
    body = {"type": "error", "error": {"type": "r", "message": "x"}}
    client = make_client(lambda request: httpx2.Response(429, json=body, headers=headers))

    with pytest.raises(LLMRateLimitError) as error:
        client.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)

    assert error.value.retry_after == expected
    assert str(error.value) == "Anthropic API rate limit reached; try again later"
    assert isinstance(error.value, LLMError)


def test_with_tools_a_rate_limit_carries_the_retry_after_seconds():
    body = {"type": "error", "error": {"type": "r", "message": "x"}}
    client = make_client(
        lambda request: httpx2.Response(429, json=body, headers={"retry-after": "7"})
    )

    with pytest.raises(LLMRateLimitError) as error:
        client.complete_with_tools(system="s", messages=MESSAGES, tools=TOOLS)

    assert error.value.retry_after == 7.0


def test_fake_client_replies_in_order_and_records_the_calls():
    fake = FakeClient([{"a": 1}, {"b": 2}])
    messages = [{"role": "user", "content": "one"}]

    first = fake.complete_json(system="s1", messages=messages, schema=SCHEMA)
    messages.append({"role": "assistant", "content": "x"})
    second = fake.complete_json(system="s2", messages=messages, schema=SCHEMA)

    assert (first.data, second.data) == ({"a": 1}, {"b": 2})
    assert fake.calls[0] == {"system": "s1", "messages": [messages[0]], "schema": SCHEMA}
    assert len(fake.calls[1]["messages"]) == 2


def test_fake_client_raises_a_scripted_exception():
    fake = FakeClient([LLMError("scripted")])

    with pytest.raises(LLMError, match="scripted"):
        fake.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)


def test_fake_client_fails_when_called_beyond_the_script():
    fake = FakeClient([{"a": 1}])
    fake.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)

    with pytest.raises(AssertionError, match="called 2 times; script has 1"):
        fake.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)


def test_no_credentials_at_all_becomes_the_credentials_llm_error(monkeypatch, tmp_path):
    # *M2.4:* o SDK levanta `TypeError` ao enviar o pedido; sem rede (o pedido nem sai).
    for name in (
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_PROFILE",
        "ANTHROPIC_CONFIG_DIR",
    ):
        monkeypatch.delenv(name, raising=False)
    # Sem perfil do `ant` em disco: a pasta pessoal e o `APPDATA` apontam para uma pasta vazia.
    for name in ("HOME", "USERPROFILE", "APPDATA"):
        monkeypatch.setenv(name, str(tmp_path))
    client = AnthropicClient("the-model")

    with pytest.raises(LLMError) as error_info:
        client.complete_json(system="sys", messages=MESSAGES, schema=SCHEMA)

    assert str(error_info.value) == (
        "no valid Anthropic credentials: set ANTHROPIC_API_KEY or run ant auth login"
    )


def test_a_type_error_from_another_cause_is_not_hidden():
    class Broken:
        class messages:  # noqa: N801
            @staticmethod
            def create(**kwargs):
                raise TypeError("something else")

    with pytest.raises(TypeError, match="something else"):
        AnthropicClient("m", client=Broken()).complete_json(
            system="s", messages=MESSAGES, schema=SCHEMA
        )


# ------------------------------------------------------------------ complete_with_tools

TOOLS = [
    {
        "name": "open_memory",
        "description": "d",
        "input_schema": {"type": "object", "properties": {"id": {"type": "integer"}}},
    }
]
TOOL_USE = {"type": "tool_use", "id": "toolu_1", "name": "open_memory", "input": {"id": 4}}
THINKING = {"type": "thinking", "thinking": "hmm", "signature": "sig-abc"}


def test_a_tool_request_carries_tools_and_effort_without_a_format():
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx2.Response(200, json=message_body("done"))

    turn = make_client(handler, effort="high").complete_with_tools(
        system="sys", messages=MESSAGES, tools=TOOLS
    )

    body = seen[0]
    assert (body["model"], body["max_tokens"], body["system"]) == ("the-model", MAX_TOKENS, "sys")
    assert body["messages"] == MESSAGES
    assert body["tools"] == TOOLS
    assert body["output_config"] == {"effort": "high"}
    assert turn == ToolTurn(
        "done", (), "end_turn", [{"type": "text", "text": "done"}], input_tokens=7, output_tokens=3
    )


def test_a_tool_use_turn_lists_the_requests_and_keeps_every_block_for_the_next_message():
    blocks = [THINKING, {"type": "text", "text": "let me look"}, TOOL_USE]
    client = reply_with(message_body(stop_reason="tool_use", blocks=blocks))

    turn = client.complete_with_tools(system="s", messages=MESSAGES, tools=TOOLS)

    assert turn.stop_reason == "tool_use"
    assert turn.text == "let me look"
    assert turn.tool_calls == (ToolCall("toolu_1", "open_memory", {"id": 4}),)
    assert turn.content == blocks  # o `thinking` com a assinatura volta intacto


@pytest.mark.parametrize("reason", ["refusal", "max_tokens", "pause_turn"])
def test_with_tools_a_stop_reason_other_than_end_turn_or_tool_use_is_an_llm_error(reason):
    client = reply_with(message_body("x", stop_reason=reason))

    with pytest.raises(LLMError, match=f"stop_reason is {reason}"):
        client.complete_with_tools(system="s", messages=MESSAGES, tools=TOOLS)


def test_a_tool_use_stop_without_a_tool_request_is_an_llm_error():
    client = reply_with(message_body("x", stop_reason="tool_use"))

    with pytest.raises(LLMError, match="no tool request"):
        client.complete_with_tools(system="s", messages=MESSAGES, tools=TOOLS)


@pytest.mark.parametrize(
    ("status", "message"),
    [
        (401, NO_CREDENTIALS),
        (429, "Anthropic API rate limit reached; try again later"),
        (500, "Anthropic API returned HTTP status 500"),
    ],
)
def test_with_tools_sdk_errors_are_translated_like_complete_json(status, message):
    client = reply_with({"type": "error", "error": {"type": "x", "message": "m"}}, status=status)

    with pytest.raises(LLMError) as error:
        client.complete_with_tools(system="s", messages=MESSAGES, tools=TOOLS)

    assert str(error.value) == message


def test_with_tools_a_connection_error_is_an_llm_error():
    def handler(request):
        raise httpx2.ConnectError("boom", request=request)

    with pytest.raises(LLMError, match="could not reach"):
        make_client(handler).complete_with_tools(system="s", messages=MESSAGES, tools=TOOLS)


def test_fake_client_serves_tool_turns_and_records_the_calls():
    first = scripted_turn("", tool_calls=[("open_memory", {"id": 1})])
    fake = FakeClient([first, scripted_turn("ok"), LLMError("scripted")])
    messages = [{"role": "user", "content": "q"}]

    assert fake.complete_with_tools(system="s", messages=messages, tools=TOOLS) is first
    messages.append({"role": "assistant", "content": first.content})
    assert fake.complete_with_tools(system="s", messages=messages, tools=TOOLS).text == "ok"
    with pytest.raises(LLMError, match="scripted"):
        fake.complete_with_tools(system="s", messages=messages, tools=TOOLS)

    assert first.stop_reason == "tool_use" and first.tool_calls[0].id == "toolu_1"
    assert first.content == [TOOL_USE | {"input": {"id": 1}}]
    assert fake.calls[0] == {"system": "s", "messages": [messages[0]], "tools": TOOLS}
    assert len(fake.calls[1]["messages"]) == 2


def test_fake_client_refuses_the_wrong_kind_of_scripted_item():
    fake = FakeClient([{"a": 1}, scripted_turn("x")])

    with pytest.raises(AssertionError, match="complete_with_tools"):
        fake.complete_with_tools(system="s", messages=MESSAGES, tools=TOOLS)
    with pytest.raises(AssertionError, match="complete_json"):
        fake.complete_json(system="s", messages=MESSAGES, schema=SCHEMA)
