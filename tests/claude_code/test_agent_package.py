"""Subagente `memoria` gerado do `harness` (PRD E10, M10.4.1)."""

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
    generated = package.write_package(tmp_path).read_text(encoding="utf-8")
    versioned = (package.PACKAGE_DIR / "agents" / "memoria.md").read_text(encoding="utf-8")
    assert versioned == generated
