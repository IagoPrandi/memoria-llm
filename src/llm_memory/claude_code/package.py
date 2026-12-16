"""Gera o subagente `memoria` do plugin do Claude Code (PRD E10, §5.4, M10.4).

O corpo é o `SYSTEM` do `harness` mais `SEARCH_INSTRUCTIONS` e uma instrução de início: o texto de
leitura é um só (princípio 2). Roda na geração do pacote, não nos hooks: importa o `harness`.
`python -m llm_memory.claude_code.package` regenera `claude-code/llm-memory/` na raiz do repo.
"""

from __future__ import annotations

from pathlib import Path

from llm_memory.harness import LIST_LIMIT, SEARCH_INSTRUCTIONS, SYSTEM

PLUGIN = "llm-memory"
SERVER = "memoria"
AGENT = "memoria"
READ_TOOLS = ("list_heads", "search_heads", "open_memory", "open_event")  # sem `ingest_event`
MAX_TURNS = 10  # D-E10-10
DESCRIPTION = (
    "Answers questions about the user's past facts, preferences, decisions and events from the "
    "persistent memory. Delegate to this agent every question about past facts, preferences, "
    "decisions or events of the user or of the user's projects."
)
START_INSTRUCTION = (
    "The start context gives today's date and the number of heads in the memory. If the memory "
    f"has up to {LIST_LIMIT} heads, call list_heads first; with more, use search_heads. The "
    "question comes from the main agent."
)
PACKAGE_DIR = Path(__file__).resolve().parents[3] / "claude-code" / PLUGIN


def tool_name(tool: str) -> str:
    return f"mcp__plugin_{PLUGIN}_{SERVER}__{tool}"


def agent_markdown() -> str:
    tools = ", ".join(tool_name(tool) for tool in READ_TOOLS)
    header = (
        f"---\nname: {AGENT}\ndescription: {DESCRIPTION}\ntools: {tools}\nmodel: sonnet\n"
        f"maxTurns: {MAX_TURNS}\n---\n"
    )
    return header + "\n\n".join((SYSTEM, SEARCH_INSTRUCTIONS, START_INSTRUCTION)) + "\n"


def write_package(root: Path) -> Path:
    path = root / "agents" / f"{AGENT}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(agent_markdown(), encoding="utf-8", newline="\n")
    return path


def main() -> None:
    print(write_package(PACKAGE_DIR))


if __name__ == "__main__":
    main()
