"""Cliente do LLM (PRD E2, §5.4): protocolo, resposta, erro, cliente real e cliente falso.

A credencial nunca passa por aqui: o SDK a resolve do ambiente. Nenhuma mensagem de erro traz
cabeçalho, corpo de requisição, chave, nem o texto enviado ou recebido (princípio 5).
"""

import json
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


@dataclass(frozen=True)
class LLMReply:
    data: dict  # JSON já validado contra o schema
    input_tokens: int
    output_tokens: int


class LLMClient(Protocol):
    def complete_json(self, *, system: str, messages: list[dict], schema: dict) -> LLMReply: ...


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

    def complete_json(self, *, system: str, messages: list[dict], schema: dict) -> LLMReply:
        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=MAX_TOKENS,
                system=system,
                messages=messages,
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": schema},
                },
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
            raise LLMError("Anthropic API rate limit reached; try again later") from error
        except anthropic.APIStatusError as error:
            raise LLMError(f"Anthropic API returned HTTP status {error.status_code}") from error
        except anthropic.APIConnectionError as error:
            raise LLMError("could not reach the Anthropic API (connection error)") from error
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


class FakeClient:
    """Respostas roteirizadas em ordem (dict ou exceção); registra cada chamada recebida."""

    def __init__(self, replies: Sequence[dict | BaseException]):
        self._replies = list(replies)
        self.calls: list[dict] = []

    def complete_json(self, *, system: str, messages: list[dict], schema: dict) -> LLMReply:
        # `messages` é copiada: a conversa cresce depois da chamada e o registro não pode mudar.
        self.calls.append({"system": system, "messages": list(messages), "schema": schema})
        if len(self.calls) > len(self._replies):
            raise AssertionError(
                f"FakeClient called {len(self.calls)} times; script has {len(self._replies)}"
            )
        reply = self._replies[len(self.calls) - 1]
        if isinstance(reply, BaseException):
            raise reply
        return LLMReply(reply, input_tokens=100, output_tokens=10)
