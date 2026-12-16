"""Gera o pacote do Claude Code: subagente, skill, hooks e MCP (PRD E10, §5.4, §5.5, M10.4/M10.5).

O corpo do subagente é o `SYSTEM` do `harness` mais `SEARCH_INSTRUCTIONS` e uma instrução de início:
o texto de leitura é um só (princípio 2). Roda na geração do pacote, não nos hooks: importa o
`harness`. `python -m llm_memory.claude_code.package` regenera `claude-code/` na raiz do repo: o
marketplace local `llm-memory-local` e o plugin `llm-memory` (D-E10-9). O pacote não contém a chave
da API (§5.6) nem caminhos da máquina: os comandos partem de `${CLAUDE_PLUGIN_ROOT}/../..`, a raiz
do repositório.
"""

from __future__ import annotations

import json
from pathlib import Path

from llm_memory import __version__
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
MARKETPLACE = "llm-memory-local"
SOURCE = "claude-code-explicit"
HOOK_EVENTS = {
    "PreCompact": "pre-compact",
    "SessionEnd": "session-end",
    "SessionStart": "session-start",
    "SubagentStart": "subagent-start",
    "SubagentStop": "subagent-stop",
}
PLUGIN_DESCRIPTION = (
    "Persistent memory for Claude Code: records the sessions, answers questions about the past "
    "through the memoria agent and writes explicit statements through the memoria skill."
)
RUN = 'uv run --directory "${CLAUDE_PLUGIN_ROOT}/../.."'  # raiz do repositório (M10.1)
REPO_DIR = Path(__file__).resolve().parents[3]
MARKETPLACE_DIR = REPO_DIR / "claude-code"
PACKAGE_DIR = MARKETPLACE_DIR / PLUGIN

SKILL_DESCRIPTION = (
    "Writes to the persistent memory what the user states explicitly. Use when the user says "
    '"lembre que", "anote que", "guarde que", "remember that", "note that", "keep in mind", or '
    'corrects a stored fact with "isso mudou", "está errado", "that changed", "that is wrong"; '
    "also to check the memory integrity or consolidate it. Questions about the past go to the "
    "memoria agent, not to this skill."
)
SKILL_BODY = """\
# Persistent memory: writing and integrity

This skill writes to the persistent memory through the MCP tool `{ingest_tool}`.
Reading is not part of it: for any question about the user's past facts, preferences, decisions or
events, delegate to the `memoria` agent.

## Explicit recording

When the user asks to remember something ("lembre que...", "anote que...", "remember that..."),
call `ingest_event` once with:

- `text`: the user's own words, literally, exactly as written, without paraphrase, summary,
  translation or added context;
- `source`: `{source}`;
- `occurred_at`: the current date and time in ISO 8601 (include the offset), when you know it.

Then tell the user that it was recorded. The tool asks for the user's confirmation at each use;
never try to bypass it. Do not record anything the user did not ask to record.

## Correction

When the user says a stored fact changed or is wrong ("isso mudou", "está errado", "that changed"),
record the new statement the same way: an explicit recording of the user's own words. The
consolidation decides whether the new memory supersedes the old one. Never edit or delete anything
in the memory: events never change and there is no forgetting.

## Integrity

- To check the memory, run `uv run --directory <repository> llm-memory check` and read the exit
  code: 0 is healthy; 1 is a missing configuration or a memory not created yet; 3 means the check
  found problems (report them to the user; fix nothing by hand).
- When `ingest_event` (or the check) reports `pending` memories, run
  `uv run --directory <repository> llm-memory consolidate`: exit code 0 is done and 6 means some
  memory is still `pending` (report it).
- `<repository>` is the folder of the llm-memory repository (the plugin lives in its
  `claude-code` folder).
"""


def tool_name(tool: str) -> str:
    return f"mcp__plugin_{PLUGIN}_{SERVER}__{tool}"


def agent_markdown() -> str:
    tools = ", ".join(tool_name(tool) for tool in READ_TOOLS)
    header = (
        f"---\nname: {AGENT}\ndescription: {DESCRIPTION}\ntools: {tools}\nmodel: sonnet\n"
        f"maxTurns: {MAX_TURNS}\n---\n"
    )
    return header + "\n\n".join((SYSTEM, SEARCH_INSTRUCTIONS, START_INSTRUCTION)) + "\n"


def skill_markdown() -> str:
    header = f"---\nname: {AGENT}\ndescription: {SKILL_DESCRIPTION}\n---\n"
    body = SKILL_BODY.replace("{ingest_tool}", tool_name("ingest_event"))
    return header + body.replace("{source}", SOURCE)


def _json(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def marketplace_json() -> str:
    return _json(
        {
            "name": MARKETPLACE,
            "owner": {"name": "llm-memory"},
            "description": "Local marketplace of the llm-memory plugin for Claude Code.",
            "plugins": [
                {"name": PLUGIN, "source": f"./{PLUGIN}", "description": PLUGIN_DESCRIPTION}
            ],
        }
    )


def plugin_json() -> str:
    return _json(
        {
            "name": PLUGIN,
            "version": __version__,
            "description": PLUGIN_DESCRIPTION,
            "author": {"name": "llm-memory"},
        }
    )


def hooks_json() -> str:
    hooks = {}
    for claude_event, command in HOOK_EVENTS.items():
        entry: dict = {
            "hooks": [{"type": "command", "command": f"{RUN} llm-memory-hook {command}"}]
        }
        if claude_event == "SubagentStart":
            entry = {"matcher": f"{PLUGIN}:{AGENT}", **entry}
        hooks[claude_event] = [entry]
    return _json({"hooks": hooks})


def mcp_json() -> str:
    # Sem `env`: `LLM_MEMORY_HOME` vem do ambiente do usuário (§5.6).
    args = ["run", "--directory", "${CLAUDE_PLUGIN_ROOT}/../..", "llm-memory", "serve"]
    return _json({"mcpServers": {SERVER: {"command": "uv", "args": args}}})


def package_files() -> dict[str, str]:
    """Caminho relativo à pasta do marketplace (`claude-code/`) → conteúdo."""
    plugin = Path(PLUGIN)
    return {
        ".claude-plugin/marketplace.json": marketplace_json(),
        (plugin / ".claude-plugin" / "plugin.json").as_posix(): plugin_json(),
        (plugin / "hooks" / "hooks.json").as_posix(): hooks_json(),
        (plugin / ".mcp.json").as_posix(): mcp_json(),
        (plugin / "agents" / f"{AGENT}.md").as_posix(): agent_markdown(),
        (plugin / "skills" / AGENT / "SKILL.md").as_posix(): skill_markdown(),
    }


def write_package(root: Path) -> list[Path]:
    """Grava o pacote inteiro em `root` (a pasta do marketplace)."""
    written = []
    for relative, content in package_files().items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        written.append(path)
    return written


def main() -> None:
    for path in write_package(MARKETPLACE_DIR):
        print(path)


if __name__ == "__main__":
    main()
