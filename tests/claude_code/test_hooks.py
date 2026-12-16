"""Entrada leve dos hooks (PRD E10, M10.3.2): o processo de fundo não é criado de verdade."""

import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from llm_memory.claude_code import hooks, registry

TRANSCRIPT = "C:/Users/x/.claude/projects/proj/abc.jsonl"
WINDOWS = sys.platform == "win32"


class Spawner:
    def __init__(self, failures=0):
        self.calls = []
        self.failures = failures

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        if len(self.calls) <= self.failures:
            raise OSError("cannot spawn")


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_MEMORY_HOME", str(tmp_path / "dados"))
    return tmp_path / "dados"


def run(event, data, spawner, *, raw=None):
    body = raw if raw is not None else json.dumps(data, ensure_ascii=False).encode("utf-8")
    return hooks.main([event], popen=spawner, stdin=io.BytesIO(body))


def last_line(home):
    return registry.read(home)[-1]


@pytest.mark.parametrize("event", ["pre-compact", "session-end"])
def test_hook_de_gravacao_dispara_o_record_destacado_e_sai_com_zero(home, event):
    spawner = Spawner()
    assert run(event, {"session_id": "abc", "transcript_path": TRANSCRIPT}, spawner) == 0
    ((command, kwargs),) = spawner.calls
    assert command == [
        sys.executable, "-m", "llm_memory", "claude-code", "record", TRANSCRIPT, "--event", event
    ]  # fmt: skip
    assert kwargs["stdin"] == kwargs["stdout"] == kwargs["stderr"] == subprocess.DEVNULL
    if WINDOWS:
        # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB
        assert kwargs["creationflags"] == 0x00000008 | 0x00000200 | 0x01000000
    else:
        assert kwargs["start_new_session"] is True
    assert not registry.registry_path(home).exists()


def test_session_start_dispara_a_recuperacao_na_pasta_dos_projetos(home):
    spawner = Spawner()
    assert run("session-start", {"transcript_path": TRANSCRIPT}, spawner) == 0
    ((command, _),) = spawner.calls
    assert command[3:] == ["claude-code", "recover", str(Path(TRANSCRIPT).parent.parent)]


def test_entrada_e_lida_como_utf8(home):
    path = "C:/Users/José/.claude/projects/proj/sessão.jsonl"
    spawner = Spawner()
    run("session-end", {"transcript_path": path}, spawner)
    assert spawner.calls[0][0][5] == path


@pytest.mark.skipif(not WINDOWS, reason="sinalizadores do Windows")
def test_sem_permissao_para_sair_do_job_tenta_de_novo_sem_o_breakaway(home):
    spawner = Spawner(failures=1)
    assert run("session-end", {"transcript_path": TRANSCRIPT}, spawner) == 0
    flags = [kwargs["creationflags"] for _, kwargs in spawner.calls]
    assert flags == [0x01000208, 0x00000208]
    assert not registry.registry_path(home).exists()


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (b"nao e json", "JSONDecodeError"),
        (b"\xff\xfe", "UnicodeDecodeError"),
        (b"[1]", "ValueError"),
        (b'{"session_id": "abc"}', "KeyError"),
    ],
)
def test_entrada_invalida_vai_ao_registro_e_o_hook_sai_com_zero(home, capsys, raw, code):
    spawner = Spawner()
    assert run("session-end", None, spawner, raw=raw) == 0
    assert spawner.calls == []
    line = last_line(home)
    assert (line["event"], line["result"], line["code"]) == ("session-end", "failed", code)
    assert capsys.readouterr().err.startswith("llm-memory-hook: session-end failed")


def test_falha_ao_disparar_vai_ao_registro_com_a_sessao(home):
    assert run("pre-compact", {"session_id": "abc", "transcript_path": TRANSCRIPT}, Spawner(2)) == 0
    line = last_line(home)
    assert (line["session_id"], line["result"], line["code"]) == ("abc", "failed", "OSError")


def test_sem_home_a_mensagem_vai_ao_stderr_e_o_hook_sai_com_zero(monkeypatch, capsys):
    monkeypatch.delenv("LLM_MEMORY_HOME", raising=False)
    spawner = Spawner()
    assert run("session-end", {"transcript_path": TRANSCRIPT}, spawner) == 0
    assert spawner.calls == []
    assert "LLM_MEMORY_HOME" in capsys.readouterr().err


def test_evento_desconhecido_e_registro_ilegivel_tambem_saem_com_zero(home, monkeypatch, capsys):
    assert hooks.main(["nao-existe"]) == 0

    def refuse(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(registry, "append", refuse)
    assert run("session-end", None, Spawner(), raw=b"{") == 0
    assert "could not write the log" in capsys.readouterr().err


def test_importar_os_hooks_nao_carrega_a_api_nem_a_cli():
    code = (
        "import sys, llm_memory.claude_code.hooks;"
        "heavy = ('anthropic', 'llm_memory.cli', 'llm_memory.ingestion');"
        "print([m for m in heavy if m in sys.modules])"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True, timeout=60
    )
    assert result.stdout.strip() == "[]"
