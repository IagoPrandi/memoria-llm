"""Servidor MCP (PRD E4, §5.5; E9, §5.4): `list_heads`, `search_heads`, `open_memory`,
`open_event` e `ingest_event`.

`build_server` monta um `MCPServer` por processo (D15). Cada ferramenta abre o `Store` ao ser
chamada e o fecha ao terminar: o SDK roda ferramenta síncrona numa *thread* de trabalho, e a
conexão SQLite não atravessa *threads* (achado 10). Leitura abre em `mode=ro` e nunca cria o
banco; `ingest_event` abre para gravar, como o `ingest`, e é serializado por uma trava. Os erros
esperados chegam ao cliente como `ToolError` com a mensagem original (achado 11); nada vai a
`stdout` nem a `stderr`, porque em stdio `stdout` é o canal do protocolo (achado 13).
"""

import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import TypedDict

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from llm_memory import __version__
from llm_memory.config import Config, ConfigError
from llm_memory.consolidation.run import consolidate_pending
from llm_memory.ingestion.errors import IngestionError
from llm_memory.ingestion.ingest import ingest, prepare_event
from llm_memory.llm import LLMClient, LLMError
from llm_memory.read import ReadError, list_heads, open_event, open_memory, search_heads
from llm_memory.read.reader import DEFAULT_SEARCH_LIMIT, EventView, HeadList, MemoryView
from llm_memory.search import SearchError
from llm_memory.storage import Database, Layout, StorageError, Store

INSTRUCTIONS = (
    "Long-term memory about the user, kept as chains of versions. list_heads gives the current "
    "memories (heads) by title and, for each, `triggers`: a terse synthesis of each passage the "
    "memory came from; titles and triggers help you choose, they are not the memory. A head "
    "with `previous` has older versions of the same fact, which were replaced and are not in the "
    "list. To recall: pick every memory whose title or triggers relate to the question and open "
    "it with "
    "open_memory before answering; it loads the memory, its excerpts and the full text and date "
    "of every event (conversation) it came from. Triggers only point to a memory: never answer "
    "from them, or conclude that something is missing, without opening the memory. "
    "A trigger that starts with [paraphrase] has words that are not in the passage it came from: "
    "rely on it even less and open the memory. For counts, "
    "totals, amounts or lists, open every candidate memory. When an opened memory, including the "
    "full text of its events (open_event when an event comes back truncated), does not state the "
    "information asked, go back: open its `previous` and repeat the same search there (the "
    "memory, then its events), version after version, until you find the information, reach the "
    "first version (one without `previous`), or reach a memory or event that explicitly states "
    "that the information does not exist. Only then say you don't know. "
    "When the question is about an earlier, "
    "previous, original or former value, about what came before something, or about how "
    "something changed, follow `previous` (open_memory on that id) until you reach the version "
    "asked for, and answer with the value that memory states; never compute or guess an older "
    "value from the current one. When two memories disagree, the one from the more recent event "
    "prevails. When an event comes back truncated and the excerpts are not enough, call "
    "open_event with its id to read it whole. To remember a conversation, call ingest_event "
    "with its text."
)
# Descrições das ferramentas de leitura: o servidor e o agente da avaliação (E5b) usam este texto.
READ_TOOL_DESCRIPTIONS = {
    "list_heads": (
        "List every head memory as {id, title, triggers}, plus `previous` (id) when the head has "
        "older versions. For a large memory use search_heads instead."
    ),
    "search_heads": (
        "Search the head memories by words: returns up to `limit` heads (default 20, at most 50) "
        "that best match the words of `query`, best first, as {id, title, triggers}, plus "
        "`previous` (id) when the head has older versions. It matches words, not meaning: search "
        "several times, with words of the question and with concrete names the answer may use."
    ),
    "open_memory": (
        "Open one memory: title, state, `previous` (id and title of the older version it "
        "replaced or branched from), its triggers (event id, description, whether the description "
        "is a paraphrase, and excerpts) and the "
        "date and text of each event it came from (cut around the excerpts when the event is long)."
    ),
    "open_event": (
        "Open one event whole: its full text, metadata and the readable memories it triggered. "
        "Use it when open_memory returned the event truncated."
    ),
}
MISSING_DATABASE = "no memory database yet: call ingest_event to record an event first"


class RefusalView(TypedDict):
    memory_id: int
    rule: str


class IngestView(TypedDict):
    event_id: int
    memory_ids: list[int]
    discarded: int
    outcomes: dict[str, int]
    refusals: list[RefusalView]
    llm_error: str | None
    pending: int


@contextmanager
def _tool_errors() -> Iterator[None]:
    """Os erros esperados (§5.5) viram `ToolError` com a mensagem original; o resto sobe."""
    try:
        yield
    except (ReadError, IngestionError, LLMError, StorageError, ConfigError, SearchError) as error:
        raise ToolError(str(error)) from error


def _open_to_read(config: Config) -> Store:
    layout = Layout(config.home)
    if not layout.db_path.is_file():
        raise ToolError(MISSING_DATABASE)
    return Store(Database.open(layout, write=False))


def _count_pending(store: Store) -> int:
    return sum(len(store.pending_heads_of(event_id)) for event_id in store.pending_events())


def build_server(config: Config, client_factory: Callable[[str], LLMClient]) -> MCPServer:
    """`client_factory(model)` devolve o cliente do LLM (em produção, o `AnthropicClient`)."""
    server = MCPServer("llm-memory", instructions=INSTRUCTIONS, version=__version__)
    write_lock = threading.Lock()  # um processo só (D15): a trava basta para serializar

    @server.tool(name="list_heads", description=READ_TOOL_DESCRIPTIONS["list_heads"])
    def list_heads_tool() -> HeadList:
        with _tool_errors(), _open_to_read(config) as store:
            return list_heads(store)

    @server.tool(name="search_heads", description=READ_TOOL_DESCRIPTIONS["search_heads"])
    def search_heads_tool(query: str, limit: int = DEFAULT_SEARCH_LIMIT) -> HeadList:
        with _tool_errors(), _open_to_read(config) as store:
            return search_heads(store, query, limit)

    @server.tool(name="open_memory", description=READ_TOOL_DESCRIPTIONS["open_memory"])
    def open_memory_tool(id: int) -> MemoryView:
        with _tool_errors(), _open_to_read(config) as store:
            return open_memory(store, id)

    @server.tool(name="open_event", description=READ_TOOL_DESCRIPTIONS["open_event"])
    def open_event_tool(id: int) -> EventView:
        with _tool_errors(), _open_to_read(config) as store:
            return open_event(store, id)

    @server.tool()
    def ingest_event(
        text: str, occurred_at: str | None = None, source: str | None = None
    ) -> IngestView:
        """Record a conversation: save the event, extract memories and consolidate them.

        A refusal or LLM failure during consolidation is not an error: the event is saved and
        the result lists `refusals`, `llm_error` and how many memories are still `pending`.
        """
        with _tool_errors():
            prepared = prepare_event(text, source=source, occurred_at=occurred_at)
            with write_lock:
                extraction_client = client_factory(config.extraction_model)
                consolidation_client = client_factory(config.consolidation_model)
                with Store.open(Layout(config.home)) as store:
                    saved = ingest(
                        store,
                        extraction_client,
                        prepared.text,
                        source=prepared.source,
                        occurred_at=prepared.occurred_at,
                    )
                    consolidated = consolidate_pending(
                        store,
                        consolidation_client,
                        linked_by="ingestion",
                        model=config.consolidation_model,
                    )
                    pending = _count_pending(store)
        stopped = consolidated.stopped_event
        return {
            "event_id": saved.event_id,
            "memory_ids": list(saved.memory_ids),
            "discarded": saved.discarded,
            "outcomes": consolidated.outcomes,
            "refusals": [
                {"memory_id": refusal.memory_id, "rule": refusal.rule}
                for refusal in consolidated.refusals
            ],
            "llm_error": stopped.llm_error if stopped else None,
            "pending": pending,
        }

    return server
