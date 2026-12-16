"""Registro da integração com o Claude Code (§5.3): um arquivo de linhas em `LLM_MEMORY_HOME`.

Cada linha é um JSON com `at`, `event`, `session_id`, `result` e contagens; nunca texto da
conversa nem mensagem de exceção (princípio 3). Só biblioteca padrão: os hooks o importam.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

REGISTRY_NAME = "claude-code.jsonl"

RECORDED = "recorded"
NOTHING_NEW = "nothing_new"
NO_MEMORY = "no_memory"
FAILED = "failed"

RECOVERY = "recovery"


class RegistryError(Exception):
    """Linha do registro que não é JSON; a mensagem cita só o arquivo e o número da linha."""


def registry_path(home: Path) -> Path:
    return home / REGISTRY_NAME


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="microseconds")


def append(home: Path, *, event: str, result: str, at: str | None = None, **fields: object) -> None:
    """Acrescenta uma linha; campos sem valor (`None`) não entram."""
    row = {"at": at or now_iso(), "event": event, **fields, "result": result}
    row = {key: value for key, value in row.items() if value is not None}
    home.mkdir(parents=True, exist_ok=True)
    # Uma só escrita em modo de acréscimo: duas linhas de processos diferentes não se misturam.
    with registry_path(home).open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def read(home: Path) -> list[dict]:
    path = registry_path(home)
    if not path.is_file():
        return []
    rows = []
    with path.open(encoding="utf-8") as handle:
        for number, raw in enumerate(handle, 1):
            if not raw.strip():
                continue
            try:
                rows.append(json.loads(raw))
            except json.JSONDecodeError as error:
                raise RegistryError(f"{path}: line {number} is not valid JSON") from error
    return rows


def no_memory_position(rows: list[dict], session_id: str) -> int:
    """Última linha de trecho sem `memory` válida desta sessão (0 se não houver; D-E10-14)."""
    return max(
        (
            row["last_line"]
            for row in rows
            if row.get("result") == NO_MEMORY and row.get("session_id") == session_id
        ),
        default=0,
    )


def last_recovery(rows: list[dict]) -> str | None:
    """Hora da última recuperação sem falha (a marca da D-E10-8); `None` se nunca houve."""
    marks = [
        row["at"] for row in rows if row.get("event") == RECOVERY and row.get("result") != FAILED
    ]
    return marks[-1] if marks else None
