"""`llm-memory claude-code record|recover` (PRD E10, M10.3.2): o contrato da CLI, `FakeClient`.

As regras de gravação (posição, trava, idempotência) são do `test_record.py`; aqui só os códigos
de saída e as linhas do registro.
"""

import pytest
from transcripts import PHRASE, REPLY, conversation

from llm_memory import cli
from llm_memory.claude_code import registry
from llm_memory.llm import FakeClient, LLMError


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_MEMORY_HOME", str(tmp_path / "dados"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return tmp_path / "dados"


@pytest.fixture
def root(tmp_path):
    folder = tmp_path / "repo"
    folder.mkdir()
    return folder


@pytest.fixture
def transcript(tmp_path):
    return conversation(tmp_path / "projetos" / "proj" / "sessao.jsonl", [PHRASE, "Entendi."])


def factory(*clients):
    pending = iter(clients)
    return lambda model: next(pending)


def record(transcript, root, *clients, event="session-end"):
    argv = ["claude-code", "record", str(transcript), "--event", event]
    return cli.main(argv, client_factory=factory(*clients), repo_root=root)


def test_record_grava_e_sai_com_zero(home, root, transcript, capsys):
    assert record(transcript, root, FakeClient([REPLY]), FakeClient([]), event="pre-compact") == 0
    (line,) = registry.read(home)
    assert (line["event"], line["session_id"], line["result"]) == (
        "pre-compact",
        "sessao",
        "recorded",
    )
    assert (line["events"], line["memories"], line["pending"]) == (1, 1, 0)
    assert (
        capsys.readouterr().out == "claude-code record: recorded, 1 events, 1 memories, 0 pending\n"
    )


def test_record_com_falha_da_api_sai_com_um_e_registra(home, root, transcript, capsys):
    assert record(transcript, root, FakeClient([LLMError("down")]), FakeClient([])) == 1
    (line,) = registry.read(home)
    assert (line["result"], line["code"]) == ("failed", "LLMError")
    assert "failed (LLMError)" in capsys.readouterr().out


def test_record_com_pending_restante_sai_com_seis(home, root, tmp_path, transcript):
    record(transcript, root, FakeClient([REPLY]), FakeClient([]))
    conversation(transcript, [PHRASE, "Entendi.", "Ana mora no Rio", "Certo."])
    rio = {"memories": [{"title": "Ana lives in Rio.", "description": "Ana lives in Rio.",
                         "excerpts": ["Ana mora no Rio"]}]}  # fmt: skip
    assert record(transcript, root, FakeClient([rio]), FakeClient([LLMError("down")])) == 6
    assert registry.read(home)[-1]["pending"] == 1


def test_recover_marca_na_primeira_vez_e_sai_com_zero(home, root, tmp_path, transcript):
    code = cli.main(
        ["claude-code", "recover", str(tmp_path / "projetos")],
        client_factory=factory(),
        repo_root=root,
    )
    assert code == 0
    (line,) = registry.read(home)
    assert (line["event"], line["result"], line["sessions"]) == ("recovery", "nothing_new", 0)


def test_dotenv_ilegivel_sai_com_um_e_registra_sem_o_conteudo(home, root, transcript, capsys):
    (root / ".env").write_bytes(b"\xff\xfe ANTHROPIC_API_KEY=segredo")
    assert record(transcript, root) == 1
    (line,) = registry.read(home)
    assert (line["result"], line["code"], line["session_id"]) == ("failed", "ConfigError", "sessao")
    assert "segredo" not in capsys.readouterr().err


def test_sem_home_e_erro_de_configuracao(monkeypatch, root, transcript, capsys):
    monkeypatch.delenv("LLM_MEMORY_HOME", raising=False)
    assert record(transcript, root) == 1
    assert "LLM_MEMORY_HOME" in capsys.readouterr().err


def test_help_do_claude_code_cita_acoes_e_o_aviso_dos_segredos(capsys):
    with pytest.raises(SystemExit) as stop:
        cli.main(["claude-code", "--help"])
    assert stop.value.code == 0
    text = " ".join(capsys.readouterr().out.split())
    for expected in ("claude-code", "record", "recover", "claude-code.jsonl"):
        assert expected in text
    assert "a secret or personal data pasted into a session is recorded as it is, for good" in text
