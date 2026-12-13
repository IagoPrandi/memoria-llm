"""Interface de linha de comando `llm-memory` (PRD E0, §5.4): esqueleto dos quatro comandos."""

import argparse
import sys
from collections.abc import Sequence

from llm_memory import __version__
from llm_memory.config import ConfigError, load

EXIT_CONFIG_ERROR = 1
EXIT_NOT_IMPLEMENTED = 2

COMMANDS = {
    "ingest": "ingest a conversation into the memory (not implemented)",
    "consolidate": "consolidate the memory periodically (not implemented)",
    "check": "check the integrity of the memory (not implemented)",
    "serve": "start the MCP server (not implemented)",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="llm-memory", description="Persistent memory for LLMs, local and in Python."
    )
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", title="commands", metavar="COMMAND")
    for name, help_text in COMMANDS.items():
        subparsers.add_parser(name, help=help_text, description=help_text)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    # Saída redirecionada no Windows usaria a página de código ANSI; a mensagem de erro pode
    # trazer o caminho do usuário e tem o travessão de "E1–E4": `stderr` é sempre UTF-8.
    sys.stderr.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help(sys.stderr)
        return EXIT_NOT_IMPLEMENTED
    try:
        load()
    except ConfigError as error:
        print(error, file=sys.stderr)
        return EXIT_CONFIG_ERROR
    print(f"{args.command}: not implemented (E1–E4)", file=sys.stderr)
    return EXIT_NOT_IMPLEMENTED
