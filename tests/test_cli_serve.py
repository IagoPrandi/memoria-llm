"""`llm-memory serve` (PRD E4, §5.6, M4.4): o contrato da CLI (códigos, `stderr`, ajuda), o servidor
sem credencial e, no teste `slow`, o processo real em stdio com o `stdio_client` do SDK."""

import logging
import os
import socket
import sys
from pathlib import Path

import anyio
import pytest
from mcp.client.client import Client
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.server.mcpserver import MCPServer

from llm_memory import cli
from llm_memory.llm import NO_CREDENTIALS, AnthropicClient
from llm_memory.mcp_server import INSTRUCTIONS

HOME_VAR = "LLM_MEMORY_HOME"
KEY_VAR = "ANTHROPIC_API_KEY"
LOOPBACK = ("127.0.0.1", "::1")
HELPER = Path(__file__).with_name("serve_with_fakes.py")


@pytest.fixture(autouse=True)
def _loopback_allowed(block_network, monkeypatch):
    """O laço do `asyncio` no Windows liga `socket`s em `127.0.0.1`: só a rede de fora segue
    bloqueada (mesmo padrão de `test_mcp_server.py`)."""
    blocked = socket.socket.connect

    def connect(self, address):
        if isinstance(address, tuple) and address[0] in LOOPBACK:
            return socket.socket.__mro__[1].connect(self, address)
        return blocked(self, address)

    monkeypatch.setattr(socket.socket, "connect", connect)


@pytest.fixture
def home(tmp_path, monkeypatch) -> Path:
    for variable in ("LLM_MEMORY_EXTRACTION_MODEL", "LLM_MEMORY_CONSOLIDATION_MODEL"):
        monkeypatch.delenv(variable, raising=False)
    path = tmp_path / "dados"
    monkeypatch.setenv(HOME_VAR, str(path))
    return path


@pytest.fixture
def started(monkeypatch) -> list[tuple[MCPServer, str]]:
    """Troca `MCPServer.run`: registra o servidor e o transporte em vez de abrir o stdio."""
    runs: list[tuple[MCPServer, str]] = []
    monkeypatch.setattr(MCPServer, "run", lambda self, transport: runs.append((self, transport)))
    return runs


def no_dotenv(tmp_path) -> Path:
    root = tmp_path / "repo"
    root.mkdir(exist_ok=True)
    return root


def test_serve_with_an_invalid_config_exits_1_on_stderr_without_starting(
    monkeypatch, started, tmp_path, capsys
):
    monkeypatch.setenv(HOME_VAR, "relative/path")

    code = cli.main(["serve"], repo_root=no_dotenv(tmp_path))

    captured = capsys.readouterr()
    assert code == 1
    assert HOME_VAR in captured.err
    assert captured.out == ""
    assert started == []


def test_serve_with_an_unreadable_dotenv_exits_1_without_its_content(
    home, monkeypatch, started, tmp_path, capsys
):
    root = no_dotenv(tmp_path)
    (root / ".env").write_bytes(b"\xff\xfe ANTHROPIC_API_KEY=segredo")
    monkeypatch.delenv(KEY_VAR, raising=False)

    code = cli.main(["serve"], repo_root=root)

    captured = capsys.readouterr()
    assert code == 1
    assert "segredo" not in captured.err
    assert captured.out == ""
    assert started == []


def test_serve_loads_the_key_runs_over_stdio_exits_0_and_prints_nothing(
    home, monkeypatch, started, tmp_path, capsys
):
    root = no_dotenv(tmp_path)
    (root / ".env").write_text(f"{KEY_VAR}=chave-falsa\n", encoding="utf-8")
    monkeypatch.setenv(KEY_VAR, "x")
    monkeypatch.delenv(KEY_VAR)  # o `monkeypatch` restaura o ambiente depois do `.env`

    code = cli.main(["serve"], repo_root=root)

    captured = capsys.readouterr()
    assert code == 0
    assert [transport for _, transport in started] == ["stdio"]
    assert os.environ[KEY_VAR] == "chave-falsa"
    assert captured.out == captured.err == ""
    assert not home.exists()  # o `serve` não consolida nem cria o banco ao iniciar (D-E4-5)


def test_serve_without_a_credential_starts_and_ingest_event_returns_the_credential_error(
    home, monkeypatch, started, tmp_path, capsys
):
    monkeypatch.delenv(KEY_VAR, raising=False)

    code = cli.main(["serve"], client_factory=AnthropicClient, repo_root=no_dotenv(tmp_path))

    assert code == 0
    assert capsys.readouterr().err == ""
    ((server, _),) = started

    async def go():
        async with Client(server) as client:
            return await client.call_tool("ingest_event", {"text": "Ana mora em Santos."})

    result = anyio.run(go)
    assert result.is_error
    assert NO_CREDENTIALS in result.content[0].text


def test_serve_help_shows_the_claude_code_registration(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["serve", "--help"])

    out = capsys.readouterr().out
    assert exit_info.value.code == 0
    assert "start the MCP server (stdio)" in out
    assert "claude mcp add llm-memory --env LLM_MEMORY_HOME=<folder>" in out
    assert "uv run --directory <repository> llm-memory serve" in out
    assert "not implemented" not in out


def test_main_help_lists_serve_without_not_implemented(capsys):
    with pytest.raises(SystemExit):
        cli.main(["--help"])

    line = next(line for line in capsys.readouterr().out.splitlines() if " serve " in line)
    assert "start the MCP server (stdio)" in line


# ------------------------------------------------------------------------ processo real (slow)


def payload(result) -> dict:
    assert not result.is_error, result.content
    return result.structured_content


@pytest.mark.slow
def test_serve_over_real_stdio_records_an_event_and_reads_the_history(tmp_path, caplog):
    root = no_dotenv(tmp_path)
    stderr_path = tmp_path / "serve.stderr"
    env = {key: value for key, value in os.environ.items() if key != KEY_VAR}
    env[HOME_VAR] = str(tmp_path / "dados")
    parameters = StdioServerParameters(
        command=sys.executable, args=[str(HELPER), str(root)], env=env
    )
    caplog.set_level(logging.ERROR, logger="mcp.client.stdio")

    async def scenario():
        with stderr_path.open("w", encoding="utf-8") as errlog:
            async with (
                stdio_client(parameters, errlog=errlog) as (read, write),
                ClientSession(read, write) as session,
            ):
                initialized = await session.initialize()
                first = payload(
                    await session.call_tool("ingest_event", {"text": "Ana mora no Rio."})
                )
                second = payload(
                    await session.call_tool("ingest_event", {"text": "Ana mora em Santos."})
                )
                heads = payload(await session.call_tool("list_heads", {}))
                newest = payload(await session.call_tool("open_memory", {"id": 2}))
                previous = payload(
                    await session.call_tool("open_memory", {"id": newest["previous"]})
                )
                event = payload(await session.call_tool("open_event", {"id": second["event_id"]}))
                return initialized, first, second, heads, newest, previous, event

    initialized, first, second, heads, newest, previous, event = anyio.run(scenario)

    assert (first["memory_ids"], first["pending"]) == ([1], 0)
    assert (second["memory_ids"], second["outcomes"]["supersede"], second["pending"]) == (
        [2],
        1,
        0,
    )
    assert initialized.instructions == INSTRUCTIONS
    assert heads["heads"] == [
        {
            "id": 2,
            "title": "Ana lives in Santos.",
            "triggers": ["Ana lives in Santos."],
            "previous": 1,
        }
    ]
    assert newest["previous"] == 1 and newest["state"] == "head"
    assert newest["previous_title"] == "Ana lives in Rio."
    assert [(e["id"], e["text"], e["truncated"]) for e in newest["events"]] == [
        (2, "Ana mora em Santos.", False)
    ]
    assert "previous_title" not in previous
    assert (previous["state"], previous["title"], previous["previous"]) == (
        "depths",
        "Ana lives in Rio.",
        None,
    )
    assert event["text"] == "Ana mora em Santos."
    assert event["siblings"] == [{"id": 2, "title": "Ana lives in Santos."}]
    # Nada além do protocolo em `stdout`: uma linha que não fosse JSON-RPC faria o `stdio_client`
    # registrar "Failed to parse JSONRPC message from server"; `stderr` do processo também vazio.
    assert [record.getMessage() for record in caplog.records] == []
    assert stderr_path.read_text(encoding="utf-8") == ""
