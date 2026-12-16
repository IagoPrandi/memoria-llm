"""Entrada leve dos hooks do Claude Code: `llm-memory-hook <evento>` (PRD E10, D-E10-12, §5.3).

Só biblioteca padrão, `config` e o registro (sem `anthropic`, `cli`, `ingestion` nem
`consolidation`): o `import` da API leva segundos e o `SessionEnd` tem 1,5 s. O hook lê a entrada
JSON (UTF-8), dispara `llm-memory claude-code record|recover` destacado, para sobreviver ao fim da
sessão, e sai. Sai sempre com 0: a falha vai ao registro e a sessão segue (§5.6).
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import BinaryIO

from llm_memory.claude_code import registry
from llm_memory.config import ConfigError, load

RECORD_EVENTS = ("pre-compact", "session-end")
START_EVENT = "session-start"
EVENTS = (*RECORD_EVENTS, START_EVENT)

# Sinalizadores do Windows (`subprocess` só os define lá): processo fora do console e do grupo do
# Claude Code, e fora do *job* dele (`BREAKAWAY`), para viver depois do fim da sessão (M10.1).
_DETACHED_PROCESS = 0x00000008
_CREATE_NEW_PROCESS_GROUP = 0x00000200
_CREATE_BREAKAWAY_FROM_JOB = 0x01000000

Popen = Callable[..., object]


def _command(event: str, payload: dict) -> list[str]:
    transcript = payload["transcript_path"]
    base = [sys.executable, "-m", "llm_memory", "claude-code"]
    if event == START_EVENT:
        return [*base, "recover", str(Path(transcript).parent.parent)]
    return [*base, "record", transcript, "--event", event]


def _spawn(command: list[str], popen: Popen) -> None:
    quiet = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if sys.platform != "win32":
        popen(command, start_new_session=True, **quiet)
        return
    flags = _DETACHED_PROCESS | _CREATE_NEW_PROCESS_GROUP | _CREATE_BREAKAWAY_FROM_JOB
    try:
        popen(command, creationflags=flags, **quiet)
    except OSError:
        # Job que não permite sair dele: sem `BREAKAWAY` o processo ainda se solta do console.
        popen(command, creationflags=flags & ~_CREATE_BREAKAWAY_FROM_JOB, **quiet)


def _read_payload(stdin: BinaryIO) -> dict:
    # Bytes e UTF-8: no Windows, `json.load(sys.stdin)` usaria a página de código e estragaria
    # os acentos (M10.1).
    payload = json.loads(stdin.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("input is not a JSON object")
    if not isinstance(payload.get("transcript_path"), str) or not payload["transcript_path"]:
        raise KeyError("transcript_path")
    return payload


def main(
    argv: Sequence[str] | None = None,
    *,
    popen: Popen = subprocess.Popen,
    stdin: BinaryIO | None = None,
) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1 or args[0] not in EVENTS:
        print(f"llm-memory-hook: expected one event: {', '.join(EVENTS)}", file=sys.stderr)
        return 0
    event = args[0]
    try:
        home = load().home
    except ConfigError as error:
        print(f"llm-memory-hook: {error}", file=sys.stderr)
        return 0
    payload: dict = {}
    try:
        payload = _read_payload(stdin or sys.stdin.buffer)
        _spawn(_command(event, payload), popen)
    except (ValueError, KeyError, OSError) as error:
        code = type(error).__name__
        session_id = payload.get("session_id")
        print(f"llm-memory-hook: {event} failed ({code}); see the integration log", file=sys.stderr)
        try:
            registry.append(
                home,
                event=event,
                session_id=session_id if isinstance(session_id, str) else None,
                result=registry.FAILED,
                code=code,
            )
        except OSError as log_error:  # o hook nunca sai com código ≠ 0 (§5.6)
            print(
                f"llm-memory-hook: could not write the log ({log_error.strerror})", file=sys.stderr
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
