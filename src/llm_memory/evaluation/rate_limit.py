"""Espera do `retry-after` no HTTP 429 (achado 24 da E11): só o `eval` usa; ingest, consolidate, CLI
e hook da E10 continuam sem espera.

Cada chamada ao LLM é um pedido isolado, então repeti-la depois da espera é seguro.
"""

from collections.abc import Callable

from llm_memory.llm import LLMClient, LLMRateLimitError, LLMReply, ToolTurn

RATE_LIMIT_MAX_WAIT = 300  # segundos: um `retry-after` maior que isto não se espera
RATE_LIMIT_RETRIES = 5  # esperas por chamada; esgotadas, o erro sobe


class WaitingClient:
    """Repassa as chamadas ao `client`; num `LLMRateLimitError` com `retry-after` até
    `RATE_LIMIT_MAX_WAIT` espera esse tempo e repete a chamada, até `RATE_LIMIT_RETRIES` vezes.
    Sem `retry-after`, acima do máximo ou esgotadas as esperas, relança o mesmo erro."""

    def __init__(
        self,
        client: LLMClient,
        *,
        sleep: Callable[[float], None],
        progress: Callable[[str], None],
    ):
        self._client = client
        self._sleep = sleep
        self._progress = progress

    def _call(self, method: str, **arguments):
        waits = 0
        while True:
            try:
                return getattr(self._client, method)(**arguments)
            except LLMRateLimitError as error:
                wait = error.retry_after
                if wait is None or wait > RATE_LIMIT_MAX_WAIT or waits == RATE_LIMIT_RETRIES:
                    raise
                waits += 1
                self._progress(
                    f"rate limit: waiting {wait:g} s before retrying "
                    f"({waits} of {RATE_LIMIT_RETRIES})"
                )
                self._sleep(wait)

    def complete_json(
        self, *, system: str, messages: list[dict], schema: dict, max_tokens: int | None = None
    ) -> LLMReply:
        return self._call(
            "complete_json",
            system=system,
            messages=messages,
            schema=schema,
            max_tokens=max_tokens,
        )

    def complete_with_tools(
        self, *, system: str, messages: list[dict], tools: list[dict]
    ) -> ToolTurn:
        return self._call("complete_with_tools", system=system, messages=messages, tools=tools)
