"""Entrada leve dos hooks (PRD E10, M10.3.2): o processo de fundo não é criado de verdade."""

import io
import json
import subprocess
import sys
import time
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
        # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB
        flags = kwargs["creationflags"]
        assert flags == 0x08000000 | 0x00000200 | 0x01000000
        assert flags & 0x08000000  # sem janela
        assert not flags & 0x00000008  # DETACHED_PROCESS abre console visível no lançador do venv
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
    assert flags == [0x09000200, 0x08000200]
    assert not registry.registry_path(home).exists()


@pytest.mark.skipif(not WINDOWS, reason="console do Windows")
def test_processo_de_fundo_do_venv_nao_abre_janela_visivel(tmp_path):
    out = tmp_path / "probe.txt"
    script = tmp_path / "probe.py"
    script.write_text(
        "import ctypes, sys\n"
        "h = ctypes.windll.kernel32.GetConsoleWindow()\n"
        "v = bool(h) and bool(ctypes.windll.user32.IsWindowVisible(h))\n"
        "open(sys.argv[1], 'w').write(f'console={bool(h)} visible={v}')\n",
        encoding="utf-8",
    )
    hooks._spawn([sys.executable, str(script), str(out)], subprocess.Popen)
    deadline = time.monotonic() + 5
    while not out.exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    time.sleep(0.1)
    # Sem console nenhum (não só invisível: em terminal virtual o console de `DETACHED_PROCESS`
    # também não aparece, mas num `conhost` aparece).
    assert out.read_text() == "console=False visible=False"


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


MEMORIA = {"agent_type": "llm-memory:memoria", "agent_id": "a1", "session_id": "s1"}


def run_subagent(event, data, capsys):
    assert run(event, data, Spawner()) == 0
    return capsys.readouterr().out


def test_check_leve_e_igual_ao_do_harness():
    from llm_memory import harness
    from llm_memory.claude_code import texts

    assert texts.CHECK == harness.CHECK


def test_primeiro_termino_bloqueia_com_o_check_e_o_segundo_libera(home, capsys):
    from llm_memory.claude_code.texts import CHECK

    first = run_subagent("subagent-stop", {**MEMORIA, "stop_hook_active": False}, capsys)
    assert json.loads(first) == {"decision": "block", "reason": CHECK}
    second = run_subagent("subagent-stop", {**MEMORIA, "stop_hook_active": True}, capsys)
    assert second == ""


@pytest.mark.parametrize("event", ["subagent-start", "subagent-stop"])
def test_outro_agent_type_nunca_e_bloqueado_nem_recebe_contexto(home, capsys, event):
    other = {"agent_type": "Explore", "agent_id": "a2", "session_id": "s1"}
    assert run_subagent(event, other, capsys) == ""
    assert not registry.registry_path(home).exists()


def test_subagent_start_traz_a_data_e_a_contagem_de_heads(home, capsys):
    from llm_memory.storage import Store
    from llm_memory.storage.layout import Layout

    with Store.open(Layout(home)) as store:
        store.add_event_with_heads(
            "A. B. C.",
            None,
            None,
            "2026-12-13T00:00:00Z",
            [(title, "d", [title], False) for title in ("A", "B", "C")],
        )
    out = json.loads(run_subagent("subagent-start", MEMORIA, capsys))
    output = out["hookSpecificOutput"]
    assert output["hookEventName"] == "SubagentStart"
    today = __import__("datetime").date.today().isoformat()
    assert output["additionalContext"] == f"Today is {today}.\n\nThe memory has 3 heads."
    assert not registry.registry_path(home).exists()


def test_subagent_start_sem_banco_conta_zero_e_nao_cria_nada(home, capsys):
    out = json.loads(run_subagent("subagent-start", MEMORIA, capsys))
    assert out["hookSpecificOutput"]["additionalContext"].endswith("The memory has 0 heads.")
    assert not home.exists()


def test_subagent_start_sem_a_pasta_de_dados_avisa_e_nao_da_contexto(monkeypatch, capsys):
    monkeypatch.delenv("LLM_MEMORY_HOME", raising=False)
    assert run("subagent-start", MEMORIA, Spawner()) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "LLM_MEMORY_HOME" in captured.err


def test_subagent_com_json_invalido_registra_a_falha_e_sai_com_zero(home, capsys):
    assert run("subagent-stop", None, Spawner(), raw=b"{") == 0
    assert "failed" in capsys.readouterr().err
    assert last_line(home)["result"] == registry.FAILED


def test_subagent_stop_sem_a_pasta_de_dados_ainda_bloqueia_com_o_check(monkeypatch, capsys):
    from llm_memory.claude_code.texts import CHECK

    monkeypatch.delenv("LLM_MEMORY_HOME", raising=False)
    out = run_subagent("subagent-stop", MEMORIA, capsys)
    assert json.loads(out) == {"decision": "block", "reason": CHECK}
