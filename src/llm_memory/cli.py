"""Interface de linha de comando `llm-memory` (PRD E0, §5.4; PRD E1, §5.10).

`check` é real desde a E1 e `ingest` desde a E2 (§5.8); `eval` é da E5a (PRD E5a, §5.8) e não usa
`LLM_MEMORY_HOME`; `consolidate` e `serve` seguem esqueleto até as E3 e E4.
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
    load_models,
    within_repository,
)
from llm_memory.evaluation.dataset import DatasetError, load_knowledge_update
from llm_memory.evaluation.pricing import PricingError
from llm_memory.evaluation.run import (
    DEFAULT_ANSWER_MODEL,
    DEFAULT_JUDGE_MODEL,
    CostCeilingError,
    EvalError,
    format_summary,
    run_eval,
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
EXIT_COST_CEILING = 5  # `eval`: o teto de custo foi atingido
# Pasta de dados ou `memory.db` ausente: não há o que verificar (e nada é criado).
EXIT_NOTHING_TO_CHECK = 1

COMMANDS = {
    "ingest": "ingest a conversation into the memory",
    "consolidate": "consolidate the memory periodically (not implemented)",
    "check": "check the integrity of the memory without changing anything",
    "eval": "measure succession against a flat memory on LongMemEval questions (E5a)",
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
        if name == "eval":
            _add_eval_arguments(subparser)
    return parser


def _add_eval_arguments(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument("dataset", metavar="DATASET", help="path of the LongMemEval JSON file")
    subparser.add_argument(
        "--out", metavar="DIR", required=True, help="results folder, outside the repository"
    )
    subparser.add_argument(
        "--max-cost-usd",
        metavar="X",
        type=float,
        required=True,
        help="stop before a question when the accumulated cost is above X (US$)",
    )
    subparser.add_argument("--limit", metavar="N", type=int, help="run only the first N questions")
    subparser.add_argument(
        "--question-id",
        metavar="ID",
        action="append",
        dest="question_ids",
        default=[],
        help="run only this question (repeatable)",
    )
    subparser.add_argument(
        "--answer-model",
        metavar="M",
        default=DEFAULT_ANSWER_MODEL,
        help="model that answers (default: %(default)s)",
    )
    subparser.add_argument(
        "--judge-model",
        metavar="M",
        default=DEFAULT_JUDGE_MODEL,
        help="model that judges (default: %(default)s)",
    )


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
    if args.command == "eval":
        # O `eval` guarda tudo em `--out` (PRD E5a, §5.2): `LLM_MEMORY_HOME` não é lida nem exigida.
        return run_eval_command(args, client_factory, repo_root)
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


def run_eval_command(
    args: argparse.Namespace, client_factory: ClientFactory, repo_root: Path | None
) -> int:
    """`llm-memory eval` (PRD E5a, §5.8): 0 concluído; 1 configuração, entrada ou LLM; 5 teto.

    Extração e consolidação usam os modelos da configuração, com o `effort` do cliente (`low`,
    D-E5a-6). Nenhuma mensagem traz conteúdo de `event`, `title`, resposta ou a chave.
    """
    try:
        root = repo_root or find_repo_root(Path(__file__))
        out = Path(args.out)
        if within_repository(out, root):
            raise ConfigError(f"--out must be outside the repository ({root}): {out.resolve()}")
        extraction_model, consolidation_model = load_models()
        models = {
            "extraction": extraction_model,
            "consolidation": consolidation_model,
            "answer": args.answer_model,
            "judge": args.judge_model,
        }
        dataset = load_knowledge_update(Path(args.dataset))
        load_api_key_from_dotenv(root, os.environ)
        summary = run_eval(
            dataset,
            out=out,
            max_cost_usd=args.max_cost_usd,
            clients={stage: client_factory(model) for stage, model in models.items()},
            models=models,
            question_ids=args.question_ids,
            limit=args.limit,
            progress=lambda message: print(message, file=sys.stderr),
        )
    except CostCeilingError as error:
        print(error, file=sys.stderr)
        return EXIT_COST_CEILING
    except (ConfigError, DatasetError, EvalError, PricingError, LLMError, OSError) as error:
        print(error, file=sys.stderr)
        return EXIT_CONFIG_ERROR
    print(format_summary(summary))
    return 0
