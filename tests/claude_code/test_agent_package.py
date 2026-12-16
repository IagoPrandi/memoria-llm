"""Subagente `memoria` gerado do `harness` (PRD E10, M10.4.1)."""

import json

from llm_memory import __version__
from llm_memory.claude_code import package
from llm_memory.harness import LIST_LIMIT, SEARCH_INSTRUCTIONS, SYSTEM


def split(markdown):
    _, header, body = markdown.split("---\n", 2)
    fields = dict(line.split(": ", 1) for line in header.splitlines())
    return fields, body


def test_corpo_contem_system_e_search_instructions_literais():
    _, body = split(package.agent_markdown())
    assert body.startswith(SYSTEM + "\n\n" + SEARCH_INSTRUCTIONS + "\n\n")
    assert str(LIST_LIMIT) in body


def test_tools_sao_so_as_quatro_de_leitura_sem_ingest_event():
    fields, _ = split(package.agent_markdown())
    tools = fields["tools"].split(", ")
    assert tools == [
        f"mcp__plugin_llm-memory_memoria__{name}"
        for name in ("list_heads", "search_heads", "open_memory", "open_event")
    ]
    assert not any("ingest_event" in tool for tool in tools)


def test_cabecalho_fixa_modelo_e_limite_de_turnos():
    fields, _ = split(package.agent_markdown())
    assert (fields["name"], fields["model"], fields["maxTurns"]) == ("memoria", "sonnet", "10")


def test_pacote_versionado_e_igual_ao_gerado(tmp_path):
    written = package.write_package(tmp_path)
    assert len(written) == len(package.package_files()) == 6
    for relative in package.package_files():
        generated = (tmp_path / relative).read_bytes()
        versioned = (package.MARKETPLACE_DIR / relative).read_bytes()
        assert versioned == generated, relative
    versioned_files = {
        path.relative_to(package.MARKETPLACE_DIR).as_posix()
        for path in package.MARKETPLACE_DIR.rglob("*")
        if path.is_file()
    }
    assert versioned_files == set(package.package_files())  # nada além do gerado


def test_pacote_nao_contem_chave_da_api_nem_caminho_da_maquina():
    for relative, content in package.package_files().items():
        assert "ANTHROPIC_API_KEY=" not in content, relative
        assert "sk-ant" not in content, relative
        assert "C:/Users" not in content and "C:\\\\Users" not in content, relative


def test_marketplace_e_plugin():
    marketplace = json.loads(package.marketplace_json())
    assert marketplace["name"] == "llm-memory-local"
    assert marketplace["owner"]["name"] and marketplace["description"]
    assert marketplace["plugins"][0]["name"] == "llm-memory"
    assert marketplace["plugins"][0]["source"] == "./llm-memory"
    plugin = json.loads(package.plugin_json())
    assert (plugin["name"], plugin["version"]) == ("llm-memory", __version__)
    assert plugin["description"] and plugin["author"] == {"name": "llm-memory"}


def test_hooks_chamam_o_llm_memory_hook_de_cada_evento():
    hooks = json.loads(package.hooks_json())["hooks"]
    expected = {
        "PreCompact": "pre-compact",
        "SessionEnd": "session-end",
        "SessionStart": "session-start",
        "SubagentStart": "subagent-start",
        "SubagentStop": "subagent-stop",
    }
    assert set(hooks) == set(expected)
    for event, name in expected.items():
        (entry,) = hooks[event]
        (command,) = entry["hooks"]
        assert command["command"] == (
            f'uv run --directory "${{CLAUDE_PLUGIN_ROOT}}/../.." llm-memory-hook {name}'
        )
        assert command["type"] == "command"
    assert hooks["SubagentStart"][0]["matcher"] == "llm-memory:memoria"
    assert all("matcher" not in hooks[e][0] for e in expected if e != "SubagentStart")


def test_mcp_registra_o_servidor_sem_env():
    server = json.loads(package.mcp_json())["mcpServers"]["memoria"]
    assert server["command"] == "uv"
    assert server["args"] == [
        "run",
        "--directory",
        "${CLAUDE_PLUGIN_ROOT}/../..",
        "llm-memory",
        "serve",
    ]
    assert "env" not in server  # LLM_MEMORY_HOME vem do ambiente do usuário


def test_skill_cobre_as_tres_operacoes_e_nao_le():
    markdown = package.skill_markdown()
    _, header, body = markdown.split("---\n", 2)
    fields = dict(line.split(": ", 1) for line in header.splitlines())
    assert fields["name"] == "memoria"
    for trigger in ("lembre que", "anote que", "isso mudou", "está errado", "remember that"):
        assert trigger in fields["description"]
    assert "claude-code-explicit" in body
    assert "mcp__plugin_llm-memory_memoria__ingest_event" in body
    assert "literally" in body and "without paraphrase" in body
    assert "supersede" in body and "Never edit or delete" in body
    assert "llm-memory check" in body and "llm-memory consolidate" in body
    assert "delegate to the `memoria` agent" in body
    for read_tool in package.READ_TOOLS:
        assert read_tool not in body
