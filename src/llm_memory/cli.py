"""Interface de linha de comando `llm-memory` (PRD E0, §5.4; PRD E1, §5.10).

`check` é real desde a E1; `ingest`, `consolidate` e `serve` seguem esqueleto até as E2 a E4.
"""

import argparse
import sys
from collections.abc import Sequence

from llm_memory import __version__
from llm_memory.config import Config, ConfigError, load
from llm_memory.storage import StorageError
from llm_memory.storage.check import check as check_storage

EXIT_CONFIG_ERROR = 1
EXIT_NOT_IMPLEMENTED = 2
EXIT_PROBLEMS = 3
# Pasta de dados ou `memory.db` ausente: não há o que verificar (e nada é criado).
EXIT_NOTHING_TO_CHECK = 1

COMMANDS = {
    "ingest": "ingest a conversation into the memory (not implemented)",
    "consolidate": "consolidate the memory periodically (not implemented)",
    "check": "check the integrity of the memory without changing anything",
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
    # Saída redirecionada no Windows usaria a página de código ANSI; as mensagens podem trazer o
    # caminho do usuário e nomes de arquivo, e a de "E2–E4" tem o travessão: sempre UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help(sys.stderr)
        return EXIT_NOT_IMPLEMENTED
    try:
        config = load()
    except ConfigError as error:
        print(error, file=sys.stderr)
        return EXIT_CONFIG_ERROR
    if args.command == "check":
        return run_check(config)
    print(f"{args.command}: not implemented (E2–E4)", file=sys.stderr)
    return EXIT_NOT_IMPLEMENTED


def run_check(config: Config) -> int:
    """`llm-memory check` (§5.10): 0 sem problemas; 3 com problemas, um por linha em `stdout`.

    Pasta de dados ou `memory.db` ausente: mensagem em `stderr` e código 1; nada é criado.
    """
    try:
        problems = check_storage(config.home)
    except StorageError as error:
        print(error, file=sys.stderr)
        return EXIT_NOTHING_TO_CHECK
    if not problems:
        print("check: no problems found")
        return 0
    for problem in problems:
        print(f"{problem.code}: {problem.detail}")
    return EXIT_PROBLEMS
