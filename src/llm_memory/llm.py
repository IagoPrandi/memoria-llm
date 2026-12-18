"""Cliente do LLM (PRD E2, §5.4): protocolo, resposta, erro, cliente real e cliente falso.

A credencial nunca passa por aqui: o SDK a resolve do ambiente. Nenhuma mensagem de erro traz
cabeçalho, corpo de requisição, chave, nem o texto enviado ou recebido (princípio 5).
"""

import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

import anthropic

NO_CREDENTIALS = "no valid Anthropic credentials: set ANTHROPIC_API_KEY or run ant auth login"
# Texto do `TypeError` que o SDK levanta ao enviar o pedido sem nenhuma credencial.
_SDK_NO_AUTH_MARKER = "Could not resolve authentication method"
MAX_TOKENS = 16_000
DEFAULT_EFFORT = "low"  # medido na M2.1 (achado 10); a E2 usa sempre este
SDK_MAX_RETRIES = 2


class LLMError(Exception):
    """Falha da chamada ao LLM; a mensagem é curta e sem conteúdo da conversa."""


class LLMRateLimitError(LLMError):
    """HTTP 429 da Anthropic, depois das tentativas do SDK; `retry_after` são os segundos do
    cabeçalho `retry-after` (`None` se ausente ou não numérico). Só o `eval` espera por ele
    (achado 24 da E11); os demais comandos tratam como qualquer `LLMError`."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


def _retry_after(error: anthropic.RateLimitError) -> float | None:
    """O `retry-after` da resposta em segundos; `None` se falta, não é número ou é negativo."""
    try:
        seconds = float(error.response.headers["retry-after"])
    except (KeyError, ValueError):
        return None
    return seconds if math.isfinite(seconds) and seconds >= 0 else None


@dataclass(frozen=True)
class LLMReply:
    data: dict  # JSON já validado contra o schema
    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass(frozen=True)
class ToolTurn:
    """Um turno do modelo com ferramentas; `content` são os blocos da resposta no formato da API,
    todos (inclusive `thinking` com assinatura), para voltarem como mensagem `assistant`."""

    text: str
    tool_calls: tuple[ToolCall, ...]
    stop_reason: str  # `end_turn` ou `tool_use`
    content: list[dict]
    input_tokens: int
    output_tokens: int


class LLMClient(Protocol):
    def complete_json(
        self, *, system: str, messages: list[dict], schema: dict, max_tokens: int | None = None
    ) -> LLMReply: ...


class ToolLLMClient(Protocol):
    def complete_with_tools(
        self, *, system: str, messages: list[dict], tools: list[dict]
    ) -> ToolTurn: ...


def _matches(value: Any, schema: dict) -> bool:
    """Valida o subconjunto de JSON Schema que o projeto usa (object, array, string, `enum`)."""
    kind = schema.get("type")
    if kind == "object":
        if not isinstance(value, dict):
            return False
        properties = schema.get("properties", {})
        if any(name not in value for name in schema.get("required", ())):
            return False
        if schema.get("additionalProperties") is False and set(value) - set(properties):
            return False
        return all(_matches(value[name], sub) for name, sub in properties.items() if name in value)
    if kind == "array":
        return isinstance(value, list) and all(_matches(item, schema["items"]) for item in value)
    if kind == "string":
        # *M5a.2 (achado 14):* o `enum` de cada chamada fixa os `id`s que o modelo pode devolver.
        return isinstance(value, str) and ("enum" not in schema or value in schema["enum"])
    raise ValueError(f"unsupported schema type: {kind!r}")


class AnthropicClient:
    """`anthropic.Anthropic` sem chave explícita; `client` só existe para os testes.

    `effort` vai em `output_config`; o padrão `low` mantém a E2 como estava (PRD E5a, §2.1).
    """

    def __init__(
        self, model: str, *, effort: str = DEFAULT_EFFORT, client: anthropic.Anthropic | None = None
    ):
        self.model = model
        self.effort = effort
        self._client = client or anthropic.Anthropic(max_retries=SDK_MAX_RETRIES)

    def _create(self, max_tokens: int | None = None, **request: Any) -> Any:
        """Uma chamada a `messages.create` com os erros do SDK traduzidos em `LLMError`;
        `max_tokens` padrão é `MAX_TOKENS`."""
        try:
            return self._client.messages.create(
                model=self.model, max_tokens=max_tokens or MAX_TOKENS, **request
            )
        except anthropic.AuthenticationError as error:
            raise LLMError(NO_CREDENTIALS) from error
        except TypeError as error:
            # *M2.4:* sem credencial nenhuma o SDK levanta `TypeError` ao enviar o pedido (não ao
            # criar o cliente); só esse caso é `LLMError`, qualquer outro `TypeError` sobe.
            if _SDK_NO_AUTH_MARKER not in str(error):
                raise
            raise LLMError(NO_CREDENTIALS) from error
        except anthropic.RateLimitError as error:
            raise LLMRateLimitError(
                "Anthropic API rate limit reached; try again later", _retry_after(error)
            ) from error
        except anthropic.APIStatusError as error:
            raise LLMError(f"Anthropic API returned HTTP status {error.status_code}") from error
        except anthropic.APIConnectionError as error:
            raise LLMError("could not reach the Anthropic API (connection error)") from error

    def complete_json(
        self, *, system: str, messages: list[dict], schema: dict, max_tokens: int | None = None
    ) -> LLMReply:
        response = self._create(
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            output_config={
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": schema},
            },
        )
        if response.stop_reason != "end_turn":
            raise LLMError(f"model stopped before finishing: stop_reason is {response.stop_reason}")
        text = next((block.text for block in response.content if block.type == "text"), None)
        if text is None:
            raise LLMError("model reply has no text block")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            raise LLMError("model reply is not valid JSON") from error
        if not _matches(data, schema):
            raise LLMError("model reply does not match the requested schema")
        return LLMReply(data, response.usage.input_tokens, response.usage.output_tokens)

    def complete_with_tools(
        self, *, system: str, messages: list[dict], tools: list[dict]
    ) -> ToolTurn:
        """Um turno com ferramentas (PRD E5b, §5.4); só `end_turn` e `tool_use` são aceitos."""
        response = self._create(
            system=system,
            messages=messages,
            tools=tools,
            output_config={"effort": self.effort},
        )
        if response.stop_reason not in ("end_turn", "tool_use"):
            raise LLMError(f"model stopped before finishing: stop_reason is {response.stop_reason}")
        tool_calls = tuple(
            ToolCall(block.id, block.name, block.input)
            for block in response.content
            if block.type == "tool_use"
        )
        if response.stop_reason == "tool_use" and not tool_calls:
            raise LLMError("model asked for a tool but the reply has no tool request")
        return ToolTurn(
            text="".join(block.text for block in response.content if block.type == "text"),
            tool_calls=tool_calls,
            stop_reason=response.stop_reason,
            content=[block.model_dump(exclude_none=True) for block in response.content],
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )


def scripted_turn(
    text: str = "",
    *,
    tool_calls: Sequence[tuple[str, dict]] = (),
    tokens: tuple[int, int] = (100, 10),
) -> ToolTurn:
    """`ToolTurn` roteirizado com `content` coerente: o texto e um bloco `tool_use` por pedido
    (`tool_calls` são pares nome e entrada; os `id`s são `toolu_1`, `toolu_2`, …)."""
    calls = tuple(
        ToolCall(f"toolu_{number}", name, arguments)
        for number, (name, arguments) in enumerate(tool_calls, start=1)
    )
    content: list[dict] = [{"type": "text", "text": text}] if text else []
    content += [
        {"type": "tool_use", "id": call.id, "name": call.name, "input": call.input}
        for call in calls
    ]
    return ToolTurn(text, calls, "tool_use" if calls else "end_turn", content, tokens[0], tokens[1])


class FakeClient:
    """Respostas roteirizadas em ordem (`dict`, `ToolTurn` ou exceção); registra cada chamada."""

    def __init__(self, replies: Sequence[dict | ToolTurn | BaseException]):
        self._replies = list(replies)
        self.calls: list[dict] = []

    def _next(self, call: dict) -> dict | ToolTurn:
        self.calls.append(call)
        if len(self.calls) > len(self._replies):
            raise AssertionError(
                f"FakeClient called {len(self.calls)} times; script has {len(self._replies)}"
            )
        reply = self._replies[len(self.calls) - 1]
        if isinstance(reply, BaseException):
            raise reply
        return reply

    def complete_json(
        self, *, system: str, messages: list[dict], schema: dict, max_tokens: int | None = None
    ) -> LLMReply:
        # `messages` é copiada: a conversa cresce depois da chamada e o registro não pode mudar.
        call = {"system": system, "messages": list(messages), "schema": schema}
        if max_tokens is not None:  # só aparece no registro quando a chamada o fixa
            call["max_tokens"] = max_tokens
        reply = self._next(call)
        if isinstance(reply, ToolTurn):
            raise AssertionError("FakeClient script has a ToolTurn where complete_json was called")
        return LLMReply(reply, input_tokens=100, output_tokens=10)

    def complete_with_tools(
        self, *, system: str, messages: list[dict], tools: list[dict]
    ) -> ToolTurn:
        reply = self._next({"system": system, "messages": list(messages), "tools": tools})
        if not isinstance(reply, ToolTurn):
            raise AssertionError(
                "FakeClient script has a dict where complete_with_tools was called"
            )
        return reply
