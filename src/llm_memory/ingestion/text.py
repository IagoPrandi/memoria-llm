"""Entrada do `event` (PRD E2, §5.3, D-E2-2, D-E2-9): normalização e validação dos campos.

Tudo aqui roda antes de qualquer chamada ao LLM. O texto normalizado é o gravado em `events.text`
e o usado na extração e na conferência literal.
"""

import unicodedata
from datetime import UTC, datetime

from llm_memory.ingestion.errors import IngestionError
from llm_memory.storage.db import LINE_BREAKS

MAX_EVENT_CHARS = 200_000
MAX_SOURCE_CHARS = 200
BOM = "\ufeff"
RECEIVED_AT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def _has_lone_surrogate(text: str) -> bool:
    return any("\ud800" <= character <= "\udfff" for character in text)


def decode_event_bytes(raw: bytes) -> str:
    """Decodifica `raw` em UTF-8 estrito (byte inválido é recusa) e remove o BOM inicial."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise IngestionError(
            f"event text is not valid UTF-8 (invalid byte at offset {error.start})"
        ) from error
    return text.removeprefix(BOM)


def normalize_event_text(raw: bytes | str) -> str:
    """Devolve o texto do `event` pronto para gravar, ou recusa (`IngestionError`).

    Bytes passam por UTF-8 estrito; um BOM inicial é removido. Depois: `\\r\\n` e `\\r` viram `\\n`
    e o resultado vai para NFC (D-E2-2). Recusa o vazio (ou só espaços), o substituto isolado e o
    que passa de 200.000 caracteres, contados depois da normalização (D-E2-9). As mensagens não
    repetem o texto.
    """
    text = decode_event_bytes(raw) if isinstance(raw, bytes) else raw.removeprefix(BOM)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = unicodedata.normalize("NFC", text)
    if _has_lone_surrogate(text):
        raise IngestionError("event text contains a lone surrogate")
    if not text.strip():
        raise IngestionError("event text is empty or has only whitespace")
    if len(text) > MAX_EVENT_CHARS:
        raise IngestionError(
            f"event text has {len(text)} characters; the limit is {MAX_EVENT_CHARS}"
        )
    return text


def validate_occurred_at(value: str) -> str:
    """ISO 8601 aceito por `datetime.fromisoformat`; devolvido como veio (metadado, D10)."""
    try:
        datetime.fromisoformat(value)
    except ValueError as error:
        raise IngestionError("occurred_at is not an ISO 8601 date or date-time") from error
    return value


def validate_source(value: str) -> str:
    """Texto de uma linha, até 200 caracteres, sem substituto isolado."""
    if any(character in LINE_BREAKS for character in value):
        raise IngestionError("source contains a line break")
    if _has_lone_surrogate(value):
        raise IngestionError("source contains a lone surrogate")
    if len(value) > MAX_SOURCE_CHARS:
        raise IngestionError(f"source has {len(value)} characters; the limit is {MAX_SOURCE_CHARS}")
    return value


def validate_received_at(value: str) -> str:
    """`received_at` é UTC no formato `YYYY-MM-DDTHH:MM:SSZ`, exatamente."""
    try:
        parsed = datetime.strptime(value, RECEIVED_AT_FORMAT)
    except ValueError as error:
        raise IngestionError("received_at is not UTC as YYYY-MM-DDTHH:MM:SSZ") from error
    if parsed.strftime(RECEIVED_AT_FORMAT) != value:
        raise IngestionError("received_at is not UTC as YYYY-MM-DDTHH:MM:SSZ")
    return value


def received_at_now() -> str:
    """Hora UTC de agora, no formato de `received_at` (segundos inteiros)."""
    return datetime.now(UTC).strftime(RECEIVED_AT_FORMAT)
