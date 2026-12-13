"""Interface de linha de comando `llm-memory` (PRD E0, §5.4; PRD E1, §5.10).

`check` é real desde a E1 e `ingest` desde a E2 (§5.8); `consolidate` e `serve` seguem esqueleto
até as E3 e E4.
"""

import argparse
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from llm_memory import __version__
from llm_memory.config import (
    Config,
    ConfigError,
    find_repo_root,
    load,
    load_api_key_from_dotenv,
)
from llm_memory.ingestion.errors import IngestionError, NoValidMemoryError
from llm_memory.ingestion.ingest import IngestResult, ingest, prepare_event
from llm_memory.llm import AnthropicClient, LLMClient, LLMError
from llm_memory.storage import Layout, StorageError, Store
from llm_memory.storage.check import check as check_storage

EXIT_CONFIG_ERROR = 1
EXIT_NOT_IMPLEMENTED = 2
EXIT_PROBLEMS = 3
EXIT_NO_VALID_MEMORY = 4
# Pasta de dados ou `memory.db` ausente: não há o que verificar (e nada é criado).
EXIT_NOTHING_TO_CHECK = 1

COMMANDS = {
    "ingest": "ingest a conversation into the memory",
    "consolidate": "consolidate the memory periodically (not implemented)",
    "check": "check the integrity of the memory without changing anything",
    "serve": "start the MCP server (not implemented)",
}


ClientFactory = Callable[[str], LLMClient]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="llm-memory", description="Persistent memory for LLMs, local and in Python."
    )
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", title="commands", metavar="COMMAND")
    for name, help_text in COMMANDS.items():
        subparser = subparsers.add_parser(name, help=help_text, description=help_text)
        if name == "ingest":
            subparser.add_argument(
                "file", metavar="FILE", help="path of the text file, or - for stdin"
            )
            subparser.add_argument("--source", help="where the conversation came from")
            subparser.add_argument(
                "--occurred-at", metavar="ISO8601", help="when the conversation happened"
            )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    client_factory: ClientFactory = AnthropicClient,
    repo_root: Path | None = None,
) -> int:
    """`client_factory(model)` e `repo_root` existem para os testes (sem rede nem `.env` real)."""
    # Saída redirecionada no Windows usaria a página de código ANSI; as mensagens podem trazer o
    # caminho do usuário e nomes de arquivo, e a de "E3–E4" tem o travessão: sempre UTF-8.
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
    if args.command == "ingest":
        return run_ingest(config, args, client_factory, repo_root)
    print(f"{args.command}: not implemented (E3–E4)", file=sys.stderr)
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


def _read_input(file: str) -> bytes:
    if file == "-":
        return sys.stdin.buffer.read()
    try:
        return Path(file).read_bytes()
    except OSError as error:
        raise IngestionError(f"could not read {file}: {error.strerror}") from error


def run_ingest(
    config: Config,
    args: argparse.Namespace,
    client_factory: ClientFactory,
    repo_root: Path | None,
) -> int:
    """`llm-memory ingest` (§5.8): 0 gravado; 1 entrada, configuração ou LLM; 4 nada válido.

    Nenhuma mensagem traz o texto do `event`, de um `excerpt` ou de um `title`.
    """
    try:
        # *M2.4:* toda a validação da entrada vem antes do cliente e do `Store` (nada é criado).
        prepared = prepare_event(
            _read_input(args.file), source=args.source, occurred_at=args.occurred_at
        )
        # A chave do `.env` só é lida aqui (D-E2-3): `check` e os demais comandos não a tocam.
        load_api_key_from_dotenv(repo_root or find_repo_root(Path(__file__)), os.environ)
        client = client_factory(config.extraction_model)
        with Store.open(Layout(config.home)) as store:
            result = ingest(
                store,
                client,
                prepared.text,
                source=prepared.source,
                occurred_at=prepared.occurred_at,
            )
    except NoValidMemoryError as error:
        print(error, file=sys.stderr)
        return EXIT_NO_VALID_MEMORY
    except (ConfigError, IngestionError, LLMError, StorageError) as error:
        print(error, file=sys.stderr)
        return EXIT_CONFIG_ERROR
    _report(result)
    return 0


def _report(result: IngestResult) -> None:
    ids = ", ".join(str(memory_id) for memory_id in result.memory_ids)
    print(f"ingested event {result.event_id}: memories {ids}")
    for warning in result.title_warnings:
        existing = ", ".join(str(head_id) for head_id in warning.existing_ids)
        memory_id = result.memory_ids[warning.position - 1]
        print(f"memory {memory_id} has the same title as head(s) {existing}", file=sys.stderr)
    if result.discarded:
        noun = "memory" if result.discarded == 1 else "memories"
        reasons = ", ".join(result.discard_reasons)
        print(f"discarded {result.discarded} {noun}: {reasons}", file=sys.stderr)
