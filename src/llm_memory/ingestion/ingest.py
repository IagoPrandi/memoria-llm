"""Do texto bruto ao `event` e às `memory` gravados (PRD E2, §5.5 e §5.6).

Valida a entrada antes de chamar o LLM, extrai e confere, avisa dos `title`s que já são `head` e
grava tudo numa transação. Se nenhuma `memory` sobra, nada é gravado (`NoValidMemoryError`).
"""

from dataclasses import dataclass

from llm_memory.ingestion.errors import NoValidMemoryError
from llm_memory.ingestion.extract import extract
from llm_memory.ingestion.text import (
    normalize_event_text,
    received_at_now,
    validate_occurred_at,
    validate_source,
)
from llm_memory.llm import LLMClient
from llm_memory.storage.store import Store


@dataclass(frozen=True)
class TitleWarning:
    """O `title` da `memory` `position` (a partir de 1) já é o de `head`s existentes."""

    position: int
    existing_ids: tuple[int, ...]


@dataclass(frozen=True)
class IngestResult:
    event_id: int
    memory_ids: tuple[int, ...]  # na ordem das `memory` aceitas
    title_warnings: tuple[TitleWarning, ...]  # conferidos antes da gravação
    discarded: int
    discard_reasons: tuple[str, ...]
    calls: int
    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class PreparedEvent:
    """Texto normalizado e metadados já validados: nada disso toca o LLM nem o disco."""

    text: str
    source: str | None
    occurred_at: str | None


def prepare_event(
    raw_text: bytes | str, *, source: str | None = None, occurred_at: str | None = None
) -> PreparedEvent:
    """Valida a entrada (`IngestionError`) sem chamar o LLM nem abrir o armazenamento."""
    text = normalize_event_text(raw_text)
    if source is not None:
        validate_source(source)
    if occurred_at is not None:
        validate_occurred_at(occurred_at)
    return PreparedEvent(text, source, occurred_at)


def ingest(
    store: Store,
    client: LLMClient,
    raw_text: bytes | str,
    *,
    source: str | None = None,
    occurred_at: str | None = None,
) -> IngestResult:
    """Grava o `event` e as `memory` de `raw_text`; `IngestionError` se a entrada é ruim."""
    text = prepare_event(raw_text, source=source, occurred_at=occurred_at).text
    extraction = extract(client, text)
    if not extraction.memories:
        raise NoValidMemoryError(
            extraction.discarded,
            extraction.discard_reasons,
            extraction.calls,
            extraction.input_tokens,
            extraction.output_tokens,
        )
    warnings = tuple(
        TitleWarning(position, tuple(ids))
        for position, (title, _, _, _) in enumerate(extraction.memories, start=1)
        if (ids := store.ids_for_title(title))
    )
    event_id, memory_ids = store.add_event_with_heads(
        text, occurred_at, source, received_at_now(), extraction.memories
    )
    return IngestResult(
        event_id=event_id,
        memory_ids=tuple(memory_ids),
        title_warnings=warnings,
        discarded=extraction.discarded,
        discard_reasons=extraction.discard_reasons,
        calls=extraction.calls,
        input_tokens=extraction.input_tokens,
        output_tokens=extraction.output_tokens,
    )
