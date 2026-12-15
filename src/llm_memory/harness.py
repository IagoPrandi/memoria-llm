"""*Harness* com conferência (PRD E7, §5.2, D-E7-2 a D-E7-4): lê a memória por ferramentas e
confere a resposta antes de devolvê-la.

Leitura: a primeira mensagem traz a data, o resultado de `list_heads` e a pergunta; o modelo pode
chamar `open_memory` e `open_event` (as mesmas descrições do servidor MCP, executadas por
`read/reader.py`) por até `MAX_TURNS` turnos. Acima de `LIST_LIMIT` `head`s (D-E9-3) a primeira
mensagem traz só a contagem, e o modelo ganha `search_heads` e as instruções de busca; até lá a
requisição é a da E8. Conferência: depois do primeiro `end_turn`, a resposta
volta ao modelo com `CHECK`, com as mesmas ferramentas, por até `MAX_CHECK_TURNS` turnos; o
`end_turn` dessa fase é a resposta final. Nenhuma resposta sai sem conferência. No limite de uma
fase não há resposta final, e a fase fica em `limit` (D-E7-4): devolver a resposta inicial
esconderia a falha da conferência. `ingest_event` não é oferecida: nada aqui grava no `Store`.
Nenhum conteúdo da memória sai deste módulo, só nomes e `id`s das ferramentas.
"""

import json
from dataclasses import dataclass

from llm_memory.evaluation.answer import SYSTEM as READER_SYSTEM
from llm_memory.llm import ToolCall, ToolLLMClient, ToolTurn
from llm_memory.mcp_server import INSTRUCTIONS, READ_TOOL_DESCRIPTIONS
from llm_memory.read import ReadError, list_heads, open_event, open_memory, search_heads
from llm_memory.read.reader import DEFAULT_SEARCH_LIMIT, HeadList
from llm_memory.storage import Store

MAX_TURNS = 6
MAX_CHECK_TURNS = 4
LIST_LIMIT = 150  # D-E9-3: até aqui a primeira mensagem traz o `list_heads` inteiro
SYSTEM = READER_SYSTEM + "\n\n" + INSTRUCTIONS
# Acrescentado ao `SYSTEM` acima de `LIST_LIMIT` (PRD E9, §5.3, achado 6): `INSTRUCTIONS` fica como
# está para que os bancos pequenos mandem a mesma requisição da E8.
SEARCH_INSTRUCTIONS = (
    "This memory has too many heads to list: the first message gives only their number, not "
    "the heads. Find the heads with search_heads(query, limit): it returns the "
    "heads whose title or triggers best match the words of the query, best first, in the format "
    "list_heads would use (id, title, triggers, previous); limit is 20 by default and 50 at most. "
    "The search matches words, not meaning, and a head that shares no word with the query is not "
    "returned. So search several times before you conclude that nothing is recorded: with words "
    "of the question, and with the concrete names the answer may use (items, places, people, "
    "brands, species, titles). For counts, totals or lists, search for each name that could "
    "count and ask for 50 results. Then open the candidates with open_memory, as above."
)
CHECK = (
    "Before I accept it, check your answer against the question. Does every part of it answer "
    "exactly what was asked, as stated by the memories or events you opened? Keep the ordinary "
    "meaning of the user's own words (a solo project is one the user leads; a kit used in a "
    'diorama is a kit; "last month" said recently is within the last month). If the '
    "information asked is not in what you opened, search further as the instructions say (the "
    "events, then `previous`, version after version). Change the answer only if an opened memory "
    "or event contradicts it or the fact asked is not there at all; do not turn a definite count "
    "into a range or a doubt. Then give only your final answer."
)
_ID_SCHEMA = {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]}
TOOLS = [
    {"name": name, "description": READ_TOOL_DESCRIPTIONS[name], "input_schema": _ID_SCHEMA}
    for name in ("open_memory", "open_event")
]
SEARCH_TOOL = {
    "name": "search_heads",
    "description": READ_TOOL_DESCRIPTIONS["search_heads"],
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}},
        "required": ["query"],
    },
}
_READERS = {"open_memory": open_memory, "open_event": open_event}


@dataclass(frozen=True)
class Phase:
    """Uso de uma fase (leitura ou conferência)."""

    turns: int
    tool_calls: tuple[tuple[str, int | None], ...]  # (nome, id); `id` é None se não era inteiro
    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class HarnessAnswer:
    initial: str  # primeira resposta; vazia se a leitura atingiu o limite
    final: str  # resposta conferida; vazia se alguma fase atingiu o limite
    limit: str | None  # None, "read" ou "check"
    read: Phase
    check: Phase  # zerada se a leitura atingiu o limite

    @property
    def input_tokens(self) -> int:
        return self.read.input_tokens + self.check.input_tokens

    @property
    def output_tokens(self) -> int:
        return self.read.output_tokens + self.check.output_tokens


def _id_of(call: ToolCall) -> int | None:
    value = call.input.get("id")
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _search(store: Store, call: ToolCall, with_triggers: bool) -> HeadList:
    query, limit = call.input.get("query"), call.input.get("limit", DEFAULT_SEARCH_LIMIT)
    if not isinstance(query, str):
        raise ReadError("query must be a string")
    return search_heads(store, query, limit, with_triggers=with_triggers)


def _run_tool(store: Store, call: ToolCall, with_triggers: bool) -> dict:
    """O `tool_result` do pedido; erro do modelo ou da leitura vira `is_error`, nunca encerra."""
    result = {"type": "tool_result", "tool_use_id": call.id}
    if call.name == "search_heads":
        try:
            found = _search(store, call, with_triggers)
        except ReadError as error:
            return {**result, "is_error": True, "content": str(error)}
        return {**result, "content": json.dumps(found, ensure_ascii=False)}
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


def _loop(
    client: ToolLLMClient,
    store: Store,
    messages: list[dict],
    max_turns: int,
    *,
    system: str,
    tools: list[dict],
    with_triggers: bool,
) -> tuple[ToolTurn | None, Phase]:
    """Até `max_turns` turnos; devolve o `end_turn` (None no limite) e o uso da fase."""
    calls: list[tuple[str, int | None]] = []
    input_tokens = output_tokens = 0
    for turn in range(1, max_turns + 1):
        reply = client.complete_with_tools(system=system, messages=messages, tools=tools)
        input_tokens += reply.input_tokens
        output_tokens += reply.output_tokens
        if reply.stop_reason == "end_turn":
            return reply, Phase(turn, tuple(calls), input_tokens, output_tokens)
        messages.append({"role": "assistant", "content": reply.content})
        results = []
        for call in reply.tool_calls:
            calls.append((call.name, _id_of(call)))
            results.append(_run_tool(store, call, with_triggers))
        messages.append({"role": "user", "content": results})
    return None, Phase(max_turns, tuple(calls), input_tokens, output_tokens)


def answer(
    client: ToolLLMClient,
    store: Store,
    question: str,
    question_date: str,
    *,
    with_triggers: bool = True,
) -> HarnessAnswer:
    """Leitura e conferência; `LLMError` sobe (a pergunta fica incompleta).

    `with_triggers=False` monta o `list_heads` sem `triggers` (condição `agent_plain`, M8.5).
    """
    count = len(store.heads_with_previous())
    if count <= LIST_LIMIT:
        system, tools = SYSTEM, TOOLS
        heads = list_heads(store, with_triggers=with_triggers)
        listing = f"Result of list_heads:\n{json.dumps(heads, ensure_ascii=False)}"
    else:
        system, tools = SYSTEM + "\n\n" + SEARCH_INSTRUCTIONS, [*TOOLS, SEARCH_TOOL]
        listing = f"The memory has {count} heads."
    first = f"Today is {question_date}.\n\n{listing}\n\nQuestion: {question}"
    messages: list[dict] = [{"role": "user", "content": first}]
    options = {"system": system, "tools": tools, "with_triggers": with_triggers}
    initial, read = _loop(client, store, messages, MAX_TURNS, **options)
    if initial is None:
        return HarnessAnswer("", "", "read", read, Phase(0, (), 0, 0))
    messages.append({"role": "assistant", "content": initial.content})
    messages.append({"role": "user", "content": CHECK})
    final, check = _loop(client, store, messages, MAX_CHECK_TURNS, **options)
    if final is None:
        return HarnessAnswer(initial.text, "", "check", read, check)
    return HarnessAnswer(initial.text, final.text, None, read, check)
