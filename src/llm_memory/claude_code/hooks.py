"""Entrada leve dos hooks do Claude Code: `llm-memory-hook <evento>` (PRD E10, D-E10-12, §5.3).

Só biblioteca padrão, `config`, o registro e `storage` (sem `anthropic`, `cli`, `ingestion` nem
`consolidation`): o `import` da API leva segundos e o `SessionEnd` tem 1,5 s. O hook lê a entrada
JSON (UTF-8), dispara `llm-memory claude-code record|recover` destacado, para sobreviver ao fim da
sessão, e sai. Sai sempre com 0: a falha vai ao registro e a sessão segue (§5.6).

`subagent-start` e `subagent-stop` (M10.4) não disparam processo: respondem na saída padrão, só para
o subagente `llm-memory:memoria` (§5.4).
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path
from typing import BinaryIO

from llm_memory.claude_code import registry
from llm_memory.claude_code.texts import CHECK
from llm_memory.config import ConfigError, load
from llm_memory.storage import Database
from llm_memory.storage.errors import StorageError
from llm_memory.storage.layout import Layout

RECORD_EVENTS = ("pre-compact", "session-end")
START_EVENT = "session-start"
SUBAGENT_START = "subagent-start"
SUBAGENT_STOP = "subagent-stop"
SUBAGENT_EVENTS = (SUBAGENT_START, SUBAGENT_STOP)
EVENTS = (*RECORD_EVENTS, START_EVENT, *SUBAGENT_EVENTS)
MEMORY_AGENT = "llm-memory:memoria"  # `<plugin>:<agente>` (M10.1, achado 16)

# Sinalizadores do Windows (`subprocess` só os define lá): processo sem janela, fora do grupo do
# Claude Code e fora do *job* dele (`BREAKAWAY`), para viver depois do fim da sessão (M10.1).
# `CREATE_NO_WINDOW` e não `DETACHED_PROCESS`: o `python.exe` do venv é um lançador que inicia o
# interpretador real, e sem console herdado este ganha um console novo e visível.
_CREATE_NO_WINDOW = 0x08000000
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
    flags = _CREATE_NO_WINDOW | _CREATE_NEW_PROCESS_GROUP | _CREATE_BREAKAWAY_FROM_JOB
    try:
        popen(command, creationflags=flags, **quiet)
    except OSError:
        # Job que não permite sair dele: sem `BREAKAWAY` o processo ainda nasce sem janela.
        popen(command, creationflags=flags & ~_CREATE_BREAKAWAY_FROM_JOB, **quiet)


def _read_payload(stdin: BinaryIO, *, needs_transcript: bool = True) -> dict:
    # Bytes e UTF-8: no Windows, `json.load(sys.stdin)` usaria a página de código e estragaria
    # os acentos (M10.1).
    payload = json.loads(stdin.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("input is not a JSON object")
    transcript = payload.get("transcript_path")
    if needs_transcript and (not isinstance(transcript, str) or not transcript):
        raise KeyError("transcript_path")
    return payload


def _head_count(home: Path) -> int:
    """Número de `head`s; sem banco ainda, 0 (só leitura: nada é criado)."""
    layout = Layout(home)
    if not layout.db_path.is_file():
        return 0
    database = Database.open(layout, write=False)
    try:
        return len(database.heads_with_previous())
    finally:
        database.close()


def _subagent_answer(event: str, payload: dict, home: Path | None) -> dict | None:
    """Saída do hook de subagente; `None` quando não é o `memoria` ou quando libera (§5.4)."""
    if payload.get("agent_type") != MEMORY_AGENT:
        return None
    if event == SUBAGENT_STOP:
        if payload.get("stop_hook_active") is True:  # segundo término: conferido, libera
            return None
        return {"decision": "block", "reason": CHECK}
    context = f"Today is {date.today().isoformat()}.\n\nThe memory has {_head_count(home)} heads."
    return {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": context}}


def _fail(event: str, payload: dict, error: Exception, home: Path | None) -> None:
    """Falha do hook: `stderr` e registro `failed`; `home` ausente é carregado só agora."""
    code = type(error).__name__
    session_id = payload.get("session_id")
    print(f"llm-memory-hook: {event} failed ({code}); see the integration log", file=sys.stderr)
    try:
        home = home or load().home
        registry.append(
            home,
            event=event,
            session_id=session_id if isinstance(session_id, str) else None,
            result=registry.FAILED,
            code=code,
        )
    except ConfigError as config_error:
        print(f"llm-memory-hook: {config_error}", file=sys.stderr)
    except OSError as log_error:  # o hook nunca sai com código ≠ 0 (§5.6)
        print(f"llm-memory-hook: could not write the log ({log_error.strerror})", file=sys.stderr)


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
    payload: dict = {}
    if event == SUBAGENT_STOP:
        # O bloqueio não depende da pasta de dados: a conferência é imposta mesmo sem ela (RF-29).
        try:
            payload = _read_payload(stdin or sys.stdin.buffer, needs_transcript=False)
        except ValueError as error:
            _fail(event, payload, error, None)
            return 0
        answer = _subagent_answer(event, payload, None)
        if answer is not None:
            print(json.dumps(answer))
        return 0
    try:
        home = load().home
    except ConfigError as error:
        print(f"llm-memory-hook: {error}", file=sys.stderr)
        return 0
    try:
        if event == SUBAGENT_START:
            payload = _read_payload(stdin or sys.stdin.buffer, needs_transcript=False)
            answer = _subagent_answer(event, payload, home)
            if answer is not None:
                print(json.dumps(answer))
            return 0
        payload = _read_payload(stdin or sys.stdin.buffer)
        _spawn(_command(event, payload), popen)
    except (ValueError, KeyError, OSError, StorageError) as error:
        _fail(event, payload, error, home)
    return 0


if __name__ == "__main__":
    sys.exit(main())
