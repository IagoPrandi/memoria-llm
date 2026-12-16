"""Gravação das transcrições do Claude Code na memória (PRD E10, §5.3); roda no processo de fundo.

Toda gravação pega a trava de arquivo exclusiva em `LLM_MEMORY_HOME` (D-E10-7) e lê a posição da
sessão dentro dela: o maior número de linha entre os `source`s dos `event`s
(`claude-code:<sessão>:<linha>`, D-E10-5) e as linhas `no_memory` do registro (D-E10-14). Só o que
vem depois da posição é convertido e ingerido; sem trecho novo, nenhum cliente é criado e a API
não é chamada. O resultado de cada gravação vai ao registro (`registry.py`), sem texto da conversa.
"""

from __future__ import annotations

import errno
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from llm_memory.claude_code import registry
from llm_memory.claude_code.transcript import TranscriptError, chunks, read_turns
from llm_memory.config import Config, ConfigError
from llm_memory.consolidation.run import consolidate_pending
from llm_memory.ingestion.errors import IngestionError, NoValidMemoryError
from llm_memory.ingestion.ingest import ingest, prepare_event
from llm_memory.llm import LLMClient, LLMError
from llm_memory.storage import Layout, StorageError, Store
from llm_memory.storage.db import Database

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

LOCK_NAME = "claude-code.lock"
SOURCE_PREFIX = "claude-code"
_LOCK_POLL_SECONDS = 0.05

ClientFactory = Callable[[str], LLMClient]

# Falhas esperadas: viram uma linha `failed` com o nome da classe. Qualquer outra exceção também
# vira `failed`, mas sobe (o processo sai com código ≠ 0; nada é engolido).
_EXPECTED_ERRORS = (
    TranscriptError,
    LLMError,
    IngestionError,
    StorageError,
    ConfigError,
    registry.RegistryError,
    OSError,
)


@dataclass(frozen=True)
class RecordOutcome:
    result: str
    events: int = 0
    memories: int = 0
    pending: int = 0
    code: str | None = None


class _Tally:
    """Contagens acumuladas de uma gravação, para o registro mesmo quando ela falha no meio."""

    def __init__(self) -> None:
        self.events = 0
        self.memories = 0
        self.pending = 0
        self.last_line: int | None = None


@contextmanager
def exclusive_lock(path: Path) -> Iterator[None]:
    """Trava de arquivo exclusiva e bloqueante: quem chega depois espera até a trava soltar."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        _acquire(handle)
        try:
            yield
        finally:
            _release(handle)


if sys.platform == "win32":

    def _acquire(handle) -> None:
        # `LK_LOCK` desiste depois de 10 tentativas; a espera aqui não tem limite (D-E10-7).
        while True:
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                return
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EDEADLOCK):
                    raise
                time.sleep(_LOCK_POLL_SECONDS)

    def _release(handle) -> None:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)

else:

    def _acquire(handle) -> None:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)

    def _release(handle) -> None:
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def count_pending(store: Store) -> int:
    return sum(len(store.pending_heads_of(event_id)) for event_id in store.pending_events())


def session_position(layout: Layout, session_id: str, rows: list[dict]) -> int:
    """Última linha já tratada da sessão: o `source` dos `event`s ou a linha `no_memory`."""
    return max(_source_position(layout, session_id), registry.no_memory_position(rows, session_id))


def _source_position(layout: Layout, session_id: str) -> int:
    if not layout.db_path.is_file():
        return 0
    prefix = f"{SOURCE_PREFIX}:{session_id}:"
    with Database.open(layout, write=False) as db:
        rows = db.conn.execute(
            "SELECT id, source FROM events WHERE substr(source, 1, ?) = ?", (len(prefix), prefix)
        ).fetchall()
    position = 0
    for event_id, source in rows:
        number = source[len(prefix) :]
        if not number.isdecimal():
            raise IngestionError(f"event {event_id}: source has no line number after {prefix}")
        position = max(position, int(number))
    return position


def record_transcript(
    config: Config, transcript_path: Path | str, *, event: str, client_factory: ClientFactory
) -> RecordOutcome:
    """Grava os turnos novos da transcrição; o resultado também vai ao registro (`event` é o
    nome do hook que disparou). Falha conhecida: linha `failed` e `RecordOutcome` de falha."""
    path = Path(transcript_path)
    session_id = path.stem
    tally = _Tally()
    try:
        with exclusive_lock(config.home / LOCK_NAME):
            return _record_locked(config, path, session_id, event, client_factory, tally)
    except _EXPECTED_ERRORS as error:
        return _fail(config.home, event, session_id, tally, error)
    except Exception as error:
        _fail(config.home, event, session_id, tally, error)
        raise


def _record_locked(
    config: Config,
    path: Path,
    session_id: str,
    event: str,
    client_factory: ClientFactory,
    tally: _Tally,
) -> RecordOutcome:
    layout = Layout(config.home)
    position = session_position(layout, session_id, registry.read(config.home))
    new_chunks = chunks(read_turns(path), after_line=position)
    if not new_chunks:
        registry.append(
            config.home, event=event, session_id=session_id, result=registry.NOTHING_NEW
        )
        return RecordOutcome(registry.NOTHING_NEW)
    extraction_client = client_factory(config.extraction_model)
    consolidation_client = client_factory(config.consolidation_model)
    with Store.open(layout) as store:
        for chunk in new_chunks:
            source = f"{SOURCE_PREFIX}:{session_id}:{chunk.last_line}"
            prepared = prepare_event(chunk.text, source=source, occurred_at=chunk.occurred_at)
            try:
                result = ingest(
                    store,
                    extraction_client,
                    prepared.text,
                    source=prepared.source,
                    occurred_at=prepared.occurred_at,
                )
            except NoValidMemoryError:
                # Nada foi gravado: a posição fica no registro (D-E10-14).
                registry.append(
                    config.home,
                    event=event,
                    session_id=session_id,
                    result=registry.NO_MEMORY,
                    last_line=chunk.last_line,
                )
                continue
            tally.events += 1
            tally.memories += len(result.memory_ids)
            tally.last_line = chunk.last_line
            consolidate_pending(
                store,
                consolidation_client,
                linked_by="ingestion",
                model=config.consolidation_model,
            )
            tally.pending = count_pending(store)
    if not tally.events:
        return RecordOutcome(registry.NO_MEMORY)
    _log_recorded(config.home, event, session_id, tally)
    return RecordOutcome(registry.RECORDED, tally.events, tally.memories, tally.pending)


def _log_recorded(home: Path, event: str, session_id: str, tally: _Tally) -> None:
    registry.append(
        home,
        event=event,
        session_id=session_id,
        result=registry.RECORDED,
        last_line=tally.last_line,
        events=tally.events,
        memories=tally.memories,
        pending=tally.pending,
    )


def _fail(
    home: Path, event: str, session_id: str, tally: _Tally, error: Exception
) -> RecordOutcome:
    """Linha `failed` com o nome da classe (a mensagem pode trazer texto); o que já foi gravado
    antes da falha também aparece, numa linha `recorded`."""
    if tally.events:
        _log_recorded(home, event, session_id, tally)
    code = type(error).__name__
    # A mensagem do `TranscriptError` só traz tipo e número de linha, nunca a fala.
    detail = str(error) if isinstance(error, TranscriptError) else None
    registry.append(
        home,
        event=event,
        session_id=session_id,
        result=registry.FAILED,
        code=code,
        detail=detail,
        events=tally.events or None,
    )
    return RecordOutcome(registry.FAILED, tally.events, tally.memories, tally.pending, code=code)


def recover(
    config: Config, projects_dir: Path | str, *, client_factory: ClientFactory
) -> RecordOutcome:
    """Recuperação da `SessionStart` (D-E10-8): grava os turnos novos das transcrições principais
    alteradas desde a última recuperação, de todos os projetos, e consolida o `pending`.

    A primeira recuperação só marca a hora: as sessões anteriores à instalação não entram
    (D-E10-2). A marca só avança quando nenhuma transcrição falhou, para a próxima tentar de novo.
    """
    started = registry.now_iso()
    events = memories = failures = sessions = 0
    try:
        mark = registry.last_recovery(registry.read(config.home))
        if mark is not None:
            for path in _changed_transcripts(Path(projects_dir), mark):
                sessions += 1
                outcome = record_transcript(
                    config, path, event="session-start", client_factory=client_factory
                )
                events += outcome.events
                memories += outcome.memories
                failures += outcome.result == registry.FAILED
        pending = _consolidate_periodically(config, client_factory)
    except _EXPECTED_ERRORS as error:
        registry.append(
            config.home,
            event=registry.RECOVERY,
            result=registry.FAILED,
            at=started,
            code=type(error).__name__,
        )
        return RecordOutcome(registry.FAILED, code=type(error).__name__)
    if failures:
        result = registry.FAILED
    elif events:
        result = registry.RECORDED
    else:
        result = registry.NOTHING_NEW
    registry.append(
        config.home,
        event=registry.RECOVERY,
        result=result,
        at=started,
        sessions=sessions,
        events=events,
        memories=memories,
        pending=pending,
        failures=failures or None,
    )
    return RecordOutcome(
        result, events, memories, pending, code="SessionsFailed" if failures else None
    )


def _changed_transcripts(projects_dir: Path, mark: str) -> list[Path]:
    """`projects_dir/<projeto>/<sessão>.jsonl` com `mtime` depois de `mark`; os subagentes
    (`<projeto>/<sessão>/subagents/`) ficam de fora (D-E10-4)."""
    if not projects_dir.is_dir():
        raise NotADirectoryError(f"{projects_dir}: not a folder")
    since = datetime.fromisoformat(mark).timestamp()
    return [path for path in sorted(projects_dir.glob("*/*.jsonl")) if path.stat().st_mtime > since]


def _consolidate_periodically(config: Config, client_factory: ClientFactory) -> int:
    layout = Layout(config.home)
    with exclusive_lock(config.home / LOCK_NAME):
        if not layout.db_path.is_file():
            return 0
        with Store.open(layout) as store:
            if store.pending_events():
                consolidate_pending(
                    store,
                    client_factory(config.consolidation_model),
                    linked_by="periodic",
                    model=config.consolidation_model,
                )
            return count_pending(store)
