"""Interface de linha de comando `llm-memory` (PRD E0, §5.4; PRD E1, §5.10).

`check` é real desde a E1, `ingest` desde a E2 (§5.8) e `consolidate` desde a E3 (PRD E3, §5.7);
`eval` é da E5a (PRD E5a, §5.8) e não usa `LLM_MEMORY_HOME`; `serve` é da E4 (PRD E4, §5.6): em
stdio, `stdout` é o canal do protocolo MCP e nada mais escreve nele; `ask` é da E7 (PRD E7, §5.3):
abre o banco só para leitura, responde pelo *harness* (leitura e conferência) e escreve só a
resposta conferida em `stdout`.
"""

import argparse
import datetime
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from llm_memory import __version__
from llm_memory.claude_code import registry
from llm_memory.claude_code.record import RecordOutcome, record_transcript, recover
from llm_memory.config import (
    DEFAULT_ANSWER_MODEL,
    OPENROUTER_KEY_VAR,
    Config,
    ConfigError,
    find_repo_root,
    load,
    load_answer_model,
    load_api_key_from_dotenv,
    load_models,
    within_repository,
)
from llm_memory.consolidation.run import PendingResult, consolidate_pending
from llm_memory.evaluation.answer import ALL_CONDITIONS, CONDITIONS, RAG
from llm_memory.evaluation.dataset import DatasetError, load_dataset
from llm_memory.evaluation.pricing import PricingError
from llm_memory.evaluation.run import (
    DEFAULT_JUDGE_MODEL,
    CostCeilingError,
    EmbedderLike,
    EvalError,
    format_summary,
    run_eval,
)
from llm_memory.harness import HarnessAnswer
from llm_memory.harness import answer as answer_with_harness
from llm_memory.ingestion.errors import IngestionError, NoValidMemoryError
from llm_memory.ingestion.ingest import IngestResult, ingest, prepare_event
from llm_memory.llm import NO_CREDENTIALS, AnthropicClient, LLMClient, LLMError
from llm_memory.mcp_server import build_server
from llm_memory.storage import Layout, StorageError, Store
from llm_memory.storage.check import check as check_storage
from llm_memory.storage.db import Database

EXIT_CONFIG_ERROR = 1
EXIT_NO_COMMAND = 2  # sem subcomando: a ajuda vai a `stderr`
EXIT_PROBLEMS = 3
EXIT_NO_VALID_MEMORY = 4
EXIT_COST_CEILING = 5  # `eval`: o teto de custo foi atingido
EXIT_CONSOLIDATION_INCOMPLETE = 6  # `consolidate`, `ingest`: sobrou `memory` `pending` (D-E3-8)
EXIT_TURN_LIMIT = 7  # `ask`: o *harness* parou no limite de turnos (D-E7-4)
# Pasta de dados ou `memory.db` ausente: não há o que verificar (e nada é criado).
EXIT_NOTHING_TO_CHECK = 1

COMMANDS = {
    "ingest": "ingest a conversation into the memory",
    "consolidate": "consolidate the pending memories",
    "check": "check the integrity of the memory without changing anything",
    "ask": "answer a question from the memory; the answer is checked before it is printed",
    "eval": (
        "measure the conditions agent_plain (checked answer, list_heads without triggers), "
        "agent, agent_checked (the checked answer, with the synthesis of the triggers) and "
        "flat_dated on LongMemEval questions; compacted and raw_truncated are for the large "
        "histories of longmemeval_m; rag is the classic retrieval (BM25 + embeddings + RRF) "
        "to compare with the memory"
    ),
    "serve": (
        "start the MCP server (stdio): list_heads, search_heads (for a large memory), "
        "open_memory, open_event, ingest_event"
    ),
    "claude-code": "record Claude Code transcripts in the memory (run by the hooks)",
}

# Eventos que o `claude-code record` aceita no registro (`recovery` é só do `recover`).
RECORD_EVENTS = ("pre-compact", "session-end", "record")


ClientFactory = Callable[[str], LLMClient]
EmbedderFactory = Callable[[str, Path], EmbedderLike]  # (chave, pasta do cache de vetores)


def _default_embedder(api_key: str, cache_dir: Path) -> EmbedderLike:
    """O cliente de *embeddings* da `rag`; só se importa aqui, porque exige o extra `rag`."""
    try:
        from llm_memory.evaluation.embeddings import Embedder
    except ImportError as error:
        raise ConfigError(str(error)) from error
    return Embedder(api_key=api_key, cache_dir=cache_dir)


SERVE_EPILOG = """\
Tools: list_heads lists every head (up to 150 heads in the ask harness); search_heads(query, limit)
finds the heads of a large memory (20 by default, 50 at most); open_memory and open_event read the
details; ingest_event writes.

Register it in Claude Code (use the folder of the memory data and the path of this repository):

  claude mcp add llm-memory --env LLM_MEMORY_HOME=<folder> -- \\
      uv run --directory <repository> llm-memory serve

Configuration: LLM_MEMORY_HOME (required), LLM_MEMORY_EXTRACTION_MODEL,
LLM_MEMORY_CONSOLIDATION_MODEL (the ask command also reads LLM_MEMORY_ANSWER_MODEL).
ANTHROPIC_API_KEY comes from the environment or from the .env at the repository root; without it
the server starts and only ingest_event fails.
"""

CLAUDE_CODE_EPILOG = """\
Run by the hooks of the llm-memory plugin of Claude Code, not by hand. record takes the new turns
of one session transcript (PreCompact and SessionEnd); recover, at the start of a session, takes
the transcripts changed since the last recovery in all projects.

What is recorded: the user's messages and the assistant's text. Not recorded: tool output and tool
calls, reasoning, images, the marks Claude Code injects (scheduled-task included) and the
transcripts of subagents. Sessions from before the installation are not recorded.

Warning: a secret or personal data pasted into a session is recorded as it is, for good. An event
never changes and there is no forgetting. Every run is logged in claude-code.jsonl, in the data
folder (results: recorded, nothing_new, no_memory, failed; failures log a code, never text).

Exit codes: 0 recorded or nothing new; 1 failure; 6 some memory is still pending.
"""

EVAL_EPILOG = """\
Large histories (longmemeval_m), pilot run (the estimated cost is about US$ 4.2 per question):

  llm-memory eval longmemeval_m.json --out <folder outside the repository> --max-cost-usd 6 \\
      --limit 1 --full-sessions --sample-sessions 170 \\
      --conditions agent,agent_checked,flat_dated,compacted,raw_truncated

--full-sessions needs answer_session_ids in every record. Without --conditions, the four
conditions of the oracle run: agent_plain, agent, agent_checked and flat_dated. agent and
agent_checked come from the same call and always go together. Resuming a folder with other
conditions or session options is an error.

Limits that keep every call small: the consolidation searches the heads above 60 eligible ones
(20 candidates per node); the ask harness lists up to 150 heads and gives search_heads beyond
that; flat_dated is not run above 200 thousand estimated tokens (characters / 3); compacted
summarizes at 150 thousand tokens (summaries of at most 10 thousand).

The rag condition (the classic retrieval, to compare with the memory) is never in the default
conditions. It gets the same sessions, the same reader and the same judge as the others; only the
context changes (BM25 and embeddings fused by RRF, up to 20 thousand tokens). It needs the optional
extra (uv sync --extra rag, or pip install 'llm-memory[rag]') and OPENROUTER_API_KEY in the
environment or in the .env at the repository root; without the key the run is refused before any
paid call, and the other conditions are not touched. The embeddings are cached in <--out>/rag_cache
and the summary adds the paired comparison (discordant pairs, Wilson interval, exact McNemar, cost
and latency per stage). The E11 round:

  llm-memory eval longmemeval_m_cleaned.json --out <folder outside the repository> \\
      --full-sessions --sample-sessions 170 --question-id <id> [--question-id <id> ...] \\
      --conditions rag,agent,agent_checked,flat_dated --max-cost-usd <X>
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="llm-memory", description="Persistent memory for LLMs, local and in Python."
    )
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", title="commands", metavar="COMMAND")
    for name, help_text in COMMANDS.items():
        subparser = subparsers.add_parser(name, help=help_text, description=help_text)
        if name == "serve":
            subparser.epilog = SERVE_EPILOG
            subparser.formatter_class = argparse.RawDescriptionHelpFormatter
        if name == "eval":
            subparser.epilog = EVAL_EPILOG
            subparser.formatter_class = argparse.RawDescriptionHelpFormatter
        if name == "ingest":
            subparser.add_argument(
                "file", metavar="FILE", help="path of the text file, or - for stdin"
            )
            subparser.add_argument("--source", help="where the conversation came from")
            subparser.add_argument(
                "--occurred-at", metavar="ISO8601", help="when the conversation happened"
            )
        if name == "claude-code":
            subparser.epilog = CLAUDE_CODE_EPILOG
            subparser.formatter_class = argparse.RawDescriptionHelpFormatter
            _add_claude_code_arguments(subparser)
        if name == "ask":
            subparser.add_argument("question", metavar="QUESTION", help="the question to answer")
            subparser.add_argument(
                "--date",
                metavar="YYYY-MM-DD",
                type=_parse_date,
                help="the date the model takes as today (default: today, local time)",
            )
        if name == "eval":
            _add_eval_arguments(subparser)
    return parser


def _add_claude_code_arguments(subparser: argparse.ArgumentParser) -> None:
    actions = subparser.add_subparsers(dest="claude_code_command", required=True, metavar="ACTION")
    record = actions.add_parser(
        "record", help="record the new turns of a transcript", description="Record the new turns."
    )
    record.add_argument("transcript", metavar="TRANSCRIPT", help="path of the session .jsonl")
    record.add_argument(
        "--event",
        choices=RECORD_EVENTS,
        default="record",
        help="what asked for the recording, for the log (default: %(default)s)",
    )
    recover_action = actions.add_parser(
        "recover",
        help="record the transcripts changed since the last recovery and consolidate",
        description="Record the transcripts changed since the last recovery (all projects).",
    )
    recover_action.add_argument(
        "projects_dir", metavar="PROJECTS_DIR", help="folder with one subfolder per project"
    )


def _parse_date(value: str) -> datetime.date:
    try:
        if len(value) == 10:  # `fromisoformat` também aceitaria `20240115`
            return datetime.date.fromisoformat(value)
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(f"{value!r} is not a valid date, use YYYY-MM-DD")


def _parse_conditions(value: str) -> tuple[str, ...]:
    """Lista separada por vírgulas; nomes e repetições são validados no `run_eval`."""
    names = tuple(name.strip() for name in value.split(","))
    if not all(names):
        raise argparse.ArgumentTypeError("--conditions has an empty name")
    return names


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
        "--haystack",
        metavar="FILE",
        help="LongMemEval _s JSON file, the source of the distractor sessions",
    )
    subparser.add_argument(
        "--distractors",
        metavar="N",
        type=int,
        default=0,
        help="distractor sessions drawn per question, needs --haystack (default: %(default)s)",
    )
    subparser.add_argument(
        "--full-sessions",
        action="store_true",
        help="ingest whole sessions (User: and Assistant: turns), not only the user turns",
    )
    subparser.add_argument(
        "--sample-sessions",
        metavar="N",
        type=int,
        help="keep the evidence sessions and draw the others (fixed seed per question) up to N "
        "per question (default: all sessions)",
    )
    subparser.add_argument(
        "--conditions",
        metavar="LIST",
        type=_parse_conditions,
        default=CONDITIONS,
        help="conditions to run, separated by commas, among "
        + ", ".join(ALL_CONDITIONS)
        + " (default: "
        + ",".join(CONDITIONS)
        + ")",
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
    embedder_factory: EmbedderFactory = _default_embedder,
    today: Callable[[], datetime.date] = datetime.date.today,
) -> int:
    """`client_factory(model)`, `repo_root` e `today` existem para os testes (sem rede, `.env` real
    nem relógio)."""
    # Saída redirecionada no Windows usaria a página de código ANSI; as mensagens podem trazer o
    # caminho do usuário e nomes de arquivo: sempre UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help(sys.stderr)
        return EXIT_NO_COMMAND
    if args.command == "eval":
        # O `eval` guarda tudo em `--out` (PRD E5a, §5.2): `LLM_MEMORY_HOME` não é lida nem exigida.
        return run_eval_command(args, client_factory, repo_root, embedder_factory)
    try:
        config = load()
    except ConfigError as error:
        print(error, file=sys.stderr)
        return EXIT_CONFIG_ERROR
    if args.command == "check":
        return run_check(config)
    if args.command == "ingest":
        return run_ingest(config, args, client_factory, repo_root)
    if args.command == "consolidate":
        return run_consolidate(config, client_factory, repo_root)
    if args.command == "ask":
        return run_ask(config, args, client_factory, repo_root, today())
    if args.command == "claude-code":
        return run_claude_code(config, args, client_factory, repo_root)
    return run_serve(config, client_factory, repo_root)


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


def run_serve(config: Config, client_factory: ClientFactory, repo_root: Path | None) -> int:
    """`llm-memory serve` (PRD E4, §5.6): o servidor MCP em stdio até o cliente fechar; código 0.

    1 se o `.env` não pode ser lido. Sem credencial o servidor inicia (§5.2): só `ingest_event`
    devolve o erro. Não consolida ao iniciar (D-E4-5) e nada vai a `stdout`, o canal do protocolo.
    """
    try:
        load_api_key_from_dotenv(repo_root or find_repo_root(Path(__file__)), os.environ)
    except ConfigError as error:
        print(error, file=sys.stderr)
        return EXIT_CONFIG_ERROR
    build_server(config, client_factory).run("stdio")
    return 0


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
    """`llm-memory ingest` (§5.8): 0 gravado e consolidado; 1 entrada, configuração ou LLM; 4 nada
    válido; 6 gravado, mas sobrou `memory` `pending` (o `event` e os `head`s ficam; D-E3-6, D-E3-8).

    A consolidação roda aqui, na CLI, com um segundo cliente do modelo da `consolidation`; o
    `ingest()` só extrai e grava. Nenhuma mensagem traz texto de `event`, `excerpt` ou `title`.
    """
    left = 0
    try:
        # *M2.4:* toda a validação da entrada vem antes do cliente e do `Store` (nada é criado).
        prepared = prepare_event(
            _read_input(args.file), source=args.source, occurred_at=args.occurred_at
        )
        # A chave do `.env` só é lida aqui (D-E2-3): `check` e os demais comandos não a tocam.
        load_api_key_from_dotenv(repo_root or find_repo_root(Path(__file__)), os.environ)
        client = client_factory(config.extraction_model)
        consolidation_client = client_factory(config.consolidation_model)
        with Store.open(Layout(config.home)) as store:
            result = ingest(
                store,
                client,
                prepared.text,
                source=prepared.source,
                occurred_at=prepared.occurred_at,
            )
            # O `event` já está gravado: a linha dele sai antes, e nada abaixo o desfaz.
            _report(result)
            consolidated = consolidate_pending(
                store,
                consolidation_client,
                linked_by="ingestion",
                model=config.consolidation_model,
            )
            left = _count_pending(store)
    except NoValidMemoryError as error:
        print(error, file=sys.stderr)
        return EXIT_NO_VALID_MEMORY
    except (ConfigError, IngestionError, LLMError, StorageError) as error:
        print(error, file=sys.stderr)
        return EXIT_CONFIG_ERROR
    _report_consolidation(consolidated, left)
    return _consolidation_exit_code(consolidated, left)


def run_consolidate(config: Config, client_factory: ClientFactory, repo_root: Path | None) -> int:
    """`llm-memory consolidate` (PRD E3, §5.7): 0 sem `pending` restante; 1 configuração,
    credencial ou LLM; 6 sobrou `memory` `pending` (recusa ou erro do LLM; D-E3-7, D-E3-8).

    Nenhuma mensagem traz texto de `event`, `excerpt` ou `title`: só `id`s e regras.
    """
    try:
        load_api_key_from_dotenv(repo_root or find_repo_root(Path(__file__)), os.environ)
        client = client_factory(config.consolidation_model)
        with Store.open(Layout(config.home)) as store:
            consolidated = consolidate_pending(
                store, client, linked_by="periodic", model=config.consolidation_model
            )
            left = _count_pending(store)
    except (ConfigError, LLMError, StorageError) as error:
        print(error, file=sys.stderr)
        return EXIT_CONFIG_ERROR
    _report_consolidation(consolidated, left)
    return _consolidation_exit_code(consolidated, left)


def run_claude_code(
    config: Config,
    args: argparse.Namespace,
    client_factory: ClientFactory,
    repo_root: Path | None,
) -> int:
    """`llm-memory claude-code record|recover` (PRD E10, §5.3): 0 gravado ou nada novo; 1 falha
    (a linha `failed` está no registro); 6 gravado, mas sobrou `memory` `pending`.

    Roda no processo de fundo que os hooks disparam. Nada vai a `stdout` nem ao registro com
    texto da conversa: só resultado e contagens.
    """
    is_record = args.claude_code_command == "record"
    event = args.event if is_record else registry.RECOVERY
    try:
        load_api_key_from_dotenv(repo_root or find_repo_root(Path(__file__)), os.environ)
    except ConfigError as error:
        print(error, file=sys.stderr)
        session_id = Path(args.transcript).stem if is_record else None
        registry.append(
            config.home,
            event=event,
            session_id=session_id,
            result=registry.FAILED,
            code=type(error).__name__,
        )
        return EXIT_CONFIG_ERROR
    if is_record:
        outcome = record_transcript(
            config, args.transcript, event=event, client_factory=client_factory
        )
    else:
        outcome = recover(config, args.projects_dir, client_factory=client_factory)
    return _claude_code_report(args.claude_code_command, outcome)


def _claude_code_report(action: str, outcome: RecordOutcome) -> int:
    if outcome.result == registry.FAILED:
        print(f"claude-code {action}: failed ({outcome.code}); see the integration log")
        return EXIT_CONFIG_ERROR
    print(
        f"claude-code {action}: {outcome.result}, {outcome.events} events, "
        f"{outcome.memories} memories, {outcome.pending} pending"
    )
    return EXIT_CONSOLIDATION_INCOMPLETE if outcome.pending else 0


def run_ask(
    config: Config,
    args: argparse.Namespace,
    client_factory: ClientFactory,
    repo_root: Path | None,
    today: datetime.date,
) -> int:
    """`llm-memory ask` (PRD E7, §5.3): 0 com a resposta conferida em `stdout`; 1 configuração,
    credencial, banco ausente ou LLM; 7 se o *harness* parou no limite (sem resposta; a fase vai a
    `stderr`). O banco abre só para leitura; em `stderr`, uma linha com o uso das fases.
    """
    date = args.date or today
    try:
        load_api_key_from_dotenv(repo_root or find_repo_root(Path(__file__)), os.environ)
        model = load_answer_model()
        client = client_factory(model)
        with Store(Database.open(Layout(config.home), write=False)) as store:
            result = answer_with_harness(
                client,
                store,
                args.question,
                datetime.datetime.combine(date, datetime.time()).isoformat(),
            )
    except (ConfigError, LLMError, StorageError) as error:
        print(error, file=sys.stderr)
        return EXIT_CONFIG_ERROR
    print(_usage_line(result), file=sys.stderr)
    if result.limit is not None:
        print(f"ask: turn limit reached in the {result.limit} phase; no answer", file=sys.stderr)
        return EXIT_TURN_LIMIT
    print(result.final)
    return 0


def _usage_line(result: HarnessAnswer) -> str:
    return (
        f"ask: read {result.read.turns} turns, check {result.check.turns} turns, "
        f"{len(result.read.tool_calls) + len(result.check.tool_calls)} tool calls, "
        f"{result.input_tokens} input tokens, {result.output_tokens} output tokens"
    )


def _count_pending(store: Store) -> int:
    return sum(len(store.pending_heads_of(event_id)) for event_id in store.pending_events())


def _consolidation_exit_code(result: PendingResult, left: int) -> int:
    """0 sem `pending`; 1 se parou por falta de credencial (configuração, §5.7); senão 6."""
    stopped = result.stopped_event
    if stopped is not None and stopped.llm_error == NO_CREDENTIALS:
        return EXIT_CONFIG_ERROR
    return EXIT_CONSOLIDATION_INCOMPLETE if left else 0


def _report_consolidation(result: PendingResult, left: int) -> None:
    outcomes = result.outcomes
    total = sum(outcomes.values())
    noun = "memory" if total == 1 else "memories"
    counts = ", ".join(f"{outcome} {count}" for outcome, count in outcomes.items())
    print(f"consolidated {total} {noun}: {counts}")
    for refusal in result.refusals:
        print(f"memory {refusal.memory_id}: {refusal.rule}", file=sys.stderr)
    stopped = result.stopped_event
    if stopped is not None and stopped.llm_error is not None:
        print(
            f"consolidation stopped at event {stopped.event_id}: {stopped.llm_error}",
            file=sys.stderr,
        )
    if left:
        noun = "memory" if left == 1 else "memories"
        print(f"{left} {noun} left pending", file=sys.stderr)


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
    args: argparse.Namespace,
    client_factory: ClientFactory,
    repo_root: Path | None,
    embedder_factory: EmbedderFactory = _default_embedder,
) -> int:
    """`llm-memory eval` (PRD E5a, §5.8): 0 concluído; 1 configuração, entrada ou LLM; 5 teto.
    A `rag` (PRD E11, §5.3) exige `OPENROUTER_API_KEY`: sem ela a partida é recusada (1), antes de
    qualquer chamada, e as outras condições não são tocadas.

    Extração e consolidação (a da E3, D-E3-9) usam os modelos da configuração, com o `effort` do
    cliente (`low`, D-E5a-6). Nenhuma mensagem traz conteúdo de `event`, `title`, resposta ou chave.
    """
    try:
        root = repo_root or find_repo_root(Path(__file__))
        out = Path(args.out)
        if within_repository(out, root):
            raise ConfigError(f"--out must be outside the repository ({root}): {out.resolve()}")
        embedder = None
        if RAG in args.conditions:
            load_api_key_from_dotenv(root, os.environ, OPENROUTER_KEY_VAR)
            api_key = os.environ.get(OPENROUTER_KEY_VAR)
            if not api_key:
                raise ConfigError(
                    f"the {RAG} condition needs {OPENROUTER_KEY_VAR}, in the environment or in "
                    f"the .env at {root}"
                )
            embedder = embedder_factory(api_key, out / "rag_cache")
        extraction_model, consolidation_model = load_models()
        models = {
            "extraction": extraction_model,
            "consolidation": consolidation_model,
            "answer": args.answer_model,
            "judge": args.judge_model,
        }
        dataset = load_dataset(
            Path(args.dataset),
            question_ids=args.question_ids,
            full_sessions=args.full_sessions,
            sample_sessions=args.sample_sessions,
        )
        load_api_key_from_dotenv(root, os.environ)
        summary = run_eval(
            dataset,
            out=out,
            max_cost_usd=args.max_cost_usd,
            clients={stage: client_factory(model) for stage, model in models.items()},
            models=models,
            question_ids=args.question_ids,
            limit=args.limit,
            haystack=Path(args.haystack) if args.haystack is not None else None,
            distractors=args.distractors,
            conditions=args.conditions,
            embedder=embedder,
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
