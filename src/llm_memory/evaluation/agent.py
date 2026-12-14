"""Agente da E5b (PRD E5b, §5.5, D-E5b-3): responde à pergunta lendo a memória por ferramentas.

O agente recebe a data da pergunta, o resultado de `list_heads` e a pergunta, e pode chamar
`open_memory` e `open_event` (as mesmas descrições do servidor MCP, executadas por
`read/reader.py` sobre o `Store` da pergunta). `ingest_event` não é oferecida: nada aqui grava.
Até `MAX_TURNS` turnos; passar disso encerra a pergunta com a resposta vazia e `turn_limit`.
Nenhum conteúdo da memória sai deste módulo, só nomes e `id`s das ferramentas.
"""

import json
from dataclasses import dataclass

from llm_memory.evaluation.answer import SYSTEM as READER_SYSTEM
from llm_memory.evaluation.dataset import Question
from llm_memory.llm import ToolCall, ToolLLMClient
from llm_memory.mcp_server import INSTRUCTIONS, READ_TOOL_DESCRIPTIONS
from llm_memory.read import ReadError, list_heads, open_event, open_memory
from llm_memory.storage import Store

MAX_TURNS = 6
SYSTEM = READER_SYSTEM + "\n\n" + INSTRUCTIONS
_ID_SCHEMA = {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]}
TOOLS = [
    {"name": name, "description": READ_TOOL_DESCRIPTIONS[name], "input_schema": _ID_SCHEMA}
    for name in ("open_memory", "open_event")
]
_READERS = {"open_memory": open_memory, "open_event": open_event}


@dataclass(frozen=True)
class AgentAnswer:
    text: str  # vazio quando `turn_limit`
    turns: int
    tool_calls: tuple[tuple[str, int | None], ...]  # (nome, id); `id` é None se não era inteiro
    turn_limit: bool
    input_tokens: int
    output_tokens: int


def _id_of(call: ToolCall) -> int | None:
    value = call.input.get("id")
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _run_tool(store: Store, call: ToolCall) -> dict:
    """O `tool_result` do pedido; erro do modelo ou da leitura vira `is_error`, nunca encerra."""
    result = {"type": "tool_result", "tool_use_id": call.id}
    reader = _READERS.get(call.name)
    memory_id = _id_of(call)
    if reader is None:
        return {**result, "is_error": True, "content": f"unknown tool {call.name!r}"}
    if memory_id is None:
        return {**result, "is_error": True, "content": "id must be an integer"}
    try:
        view = reader(store, memory_id)
    except ReadError as error:
        return {**result, "is_error": True, "content": str(error)}
    return {**result, "content": json.dumps(view, ensure_ascii=False)}


def answer_with_agent(client: ToolLLMClient, store: Store, question: Question) -> AgentAnswer:
    """Laço de até `MAX_TURNS` turnos; `LLMError` sobe (a pergunta fica incompleta)."""
    first = (
        f"Today is {question.question_date}.\n\n"
        f"Result of list_heads:\n{json.dumps(list_heads(store), ensure_ascii=False)}\n\n"
        f"Question: {question.question}"
    )
    messages: list[dict] = [{"role": "user", "content": first}]
    calls: list[tuple[str, int | None]] = []
    input_tokens = output_tokens = 0
    for turn in range(1, MAX_TURNS + 1):
        reply = client.complete_with_tools(system=SYSTEM, messages=messages, tools=TOOLS)
        input_tokens += reply.input_tokens
        output_tokens += reply.output_tokens
        if reply.stop_reason == "end_turn":
            return AgentAnswer(reply.text, turn, tuple(calls), False, input_tokens, output_tokens)
        messages.append({"role": "assistant", "content": reply.content})
        results = []
        for call in reply.tool_calls:
            calls.append((call.name, _id_of(call)))
            results.append(_run_tool(store, call))
        messages.append({"role": "user", "content": results})
    return AgentAnswer("", MAX_TURNS, tuple(calls), True, input_tokens, output_tokens)
