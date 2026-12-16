"""Conversor da transcrição do Claude Code (§5.2): JSONL da sessão em trechos de texto.

Mantém as falas do usuário e o texto do assistente (D-E10-3); retira o resto. Os erros citam o
tipo e o número da linha, nunca o conteúdo da conversa (princípio 3). Só biblioteca padrão e a
constante do limite, para que os hooks partam rápido.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from llm_memory.ingestion.text import MAX_EVENT_CHARS

# Marcas injetadas pelo Claude Code, retiradas com o conteúdo (D-E10-3 e `scheduled-task`).
INJECTED_TAGS = (
    "system-reminder",
    "task-notification",
    "ide_opened_file",
    "ide_selection",
    "scheduled-task",
    "command-name",
    "command-message",
    "command-args",
    "local-command-stdout",
    "local-command-stderr",
    "local-command-caveat",
)
_INJECTED_RE = re.compile(rf"<({'|'.join(INJECTED_TAGS)})\b[^>]*>.*?</\1>", re.DOTALL)
# De `pasted_content` sai só a marca: o texto colado foi trazido pelo responsável.
_PASTED_RE = re.compile(r"</?pasted_content\b[^>]*>")

# Tipos de bloco conhecidos por papel: True = tem texto e fica; False = retirado.
_USER_BLOCKS = {"text": True, "tool_result": False, "image": False, "document": False}
_ASSISTANT_BLOCKS = {
    "text": True,
    "tool_use": False,
    "thinking": False,
    "redacted_thinking": False,
    "server_tool_use": False,
    "web_search_tool_result": False,
}
_BLOCKS = {"user": _USER_BLOCKS, "assistant": _ASSISTANT_BLOCKS}
_LABELS = {"user": "User", "assistant": "Assistant"}


class TranscriptError(ValueError):
    """Transcrição fora do formato conhecido; a mensagem cita tipo e linha, não o conteúdo."""


@dataclass(frozen=True)
class Turn:
    line: int  # número da linha do JSONL, a partir de 1 (D-E10-5)
    role: str  # "user" ou "assistant"
    timestamp: str
    text: str


@dataclass(frozen=True)
class Chunk:
    text: str
    last_line: int  # linha do último turno do trecho
    occurred_at: str  # `timestamp` do primeiro turno do trecho (D-E10-6)


def _clean(text: str) -> str:
    return _PASTED_RE.sub("", _INJECTED_RE.sub("", text)).strip()


def _turn_text(row: dict, role: str, number: int) -> str:
    message = row.get("message")
    if not isinstance(message, dict) or "content" not in message:
        raise TranscriptError(f"line {number}: {role} line without message content")
    content = message["content"]
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    if not isinstance(content, list):
        raise TranscriptError(f"line {number}: {role} content is neither a string nor a list")
    known = _BLOCKS[role]
    parts = []
    for block in content:
        block_type = block.get("type") if isinstance(block, dict) else None
        if block_type not in known:
            raise TranscriptError(
                f"line {number}: unknown content block type {block_type!r} in {role} line"
            )
        if known[block_type]:
            text = block.get("text")
            if not isinstance(text, str):
                raise TranscriptError(f"line {number}: text block without text in {role} line")
            parts.append(_clean(text))
    return "\n".join(part for part in parts if part)


def read_turns(path: Path | str) -> list[Turn]:
    """Turnos de fala (`user` e `assistant`) já filtrados; turnos vazios são omitidos."""
    turns = []
    with Path(path).open(encoding="utf-8") as handle:
        for number, raw in enumerate(handle, 1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except json.JSONDecodeError as error:
                raise TranscriptError(f"line {number}: invalid JSON") from error
            if not isinstance(row, dict):
                raise TranscriptError(f"line {number}: line is not a JSON object")
            role = row.get("type")
            if role not in _BLOCKS or row.get("isSidechain") or row.get("isMeta"):
                continue
            text = _turn_text(row, role, number)
            if text:
                turns.append(Turn(number, role, row.get("timestamp", ""), text))
    return turns


def chunks(turns: list[Turn], after_line: int = 0, max_chars: int = MAX_EVENT_CHARS) -> list[Chunk]:
    """Trechos `User: …`/`Assistant: …` só dos turnos com `line > after_line` (D-E10-5).

    Cada trecho tem no máximo `max_chars` caracteres, cortado na fronteira de turno (D-E10-6).
    Um turno que sozinho passa do limite é `TranscriptError`, sem cortar no meio da fala.
    """
    result: list[Chunk] = []
    parts: list[str] = []
    size = 0
    first: Turn | None = None
    last: Turn | None = None
    for turn in turns:
        if turn.line <= after_line:
            continue
        piece = f"{_LABELS[turn.role]}: {turn.text}"
        if len(piece) > max_chars:
            raise TranscriptError(f"line {turn.line}: a single turn exceeds {max_chars} characters")
        if parts and size + 2 + len(piece) > max_chars:
            result.append(Chunk("\n\n".join(parts), last.line, first.timestamp))
            parts, size, first = [], 0, None
        size += len(piece) + (2 if parts else 0)
        parts.append(piece)
        first = first or turn
        last = turn
    if parts:
        result.append(Chunk("\n\n".join(parts), last.line, first.timestamp))
    return result
