"""Conjunto da E5a/E5b/E6/E7: perguntas do LongMemEval (PRD E5a, §5.3, D-E5a-3, D-E5a-4; PRD E5b,
§5.3, D-E5b-2; PRD E7, D-E7-5).

`load_dataset` lê o arquivo, calcula o SHA-256 dele e devolve as perguntas de qualquer tipo na
ordem do arquivo, com a seleção padrão da D-E5a-3 (`default_ids`, só *knowledge update*). Cada
pergunta vira um objeto imutável com os `event`s (só as falas do usuário, na ordem das datas) e
a evidência que o juiz usa. `load_distractors` (E6, M6.4, §5.5, D-E6-8) lê o `_s` e sorteia,
por pergunta, sessões distratoras (sem as de evidência e sem as que não têm fala do usuário).
Nenhuma mensagem de erro traz conteúdo do arquivo: só posições, chaves e contagens.
"""

import hashlib
import json
import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

KNOWLEDGE_UPDATE = "knowledge-update"
SELECTED_ANSWERABLE = 18  # D-E5a-3: as 18 primeiras sem abstenção
SELECTED_ABSTENTION = 2  # D-E5a-3: as 2 primeiras de abstenção
ABSTENTION_SUFFIX = "_abs"
REQUIRED_KEYS = (
    "question_id",
    "question",
    "answer",
    "question_date",
    "haystack_dates",
    "haystack_sessions",
    "haystack_session_ids",
)
SOURCE_PREFIX = "longmemeval:"
# Formato das datas do arquivo: `2023/05/25 (Thu) 20:21`.
_DATE = re.compile(r"(\d{4}/\d{2}/\d{2}) \([A-Za-z]{3}\) (\d{2}:\d{2})")


class DatasetError(ValueError):
    """Arquivo do conjunto ilegível ou fora do formato; a mensagem não cita conteúdo."""


@dataclass(frozen=True)
class SessionEvent:
    """O que o `ingest` recebe de uma sessão: texto, `occurred_at` ISO 8601 e `source`."""

    text: str
    occurred_at: str
    source: str


@dataclass(frozen=True)
class EvidenceTurn:
    """Turno com `has_answer`; `session` é `older` (a primeira sessão) ou `newer` (as demais)."""

    session: str
    text: str


@dataclass(frozen=True)
class Question:
    question_id: str
    question: str
    answer: str
    question_date: str
    abstention: bool
    events: tuple[SessionEvent, ...]  # em ordem de data
    evidence: tuple[EvidenceTurn, ...]  # só para o juiz; nunca entra no contexto do leitor


@dataclass(frozen=True)
class Dataset:
    sha256: str  # do arquivo lido, byte a byte
    questions: tuple[Question, ...]  # de qualquer tipo aceito pelo *parser*, na ordem do arquivo
    default_ids: tuple[str, ...]  # D-E5a-3, só *knowledge update*: respondíveis e depois `_abs`


def session_text(turns: list[dict]) -> str:
    """Texto do `event`: só os turnos `user`, na ordem, separados por linha em branco."""
    return "\n\n".join(turn["content"] for turn in turns if turn["role"] == "user")


def iso_date(value: object) -> str:
    """`2023/05/25 (Thu) 20:21` vira `2023-05-25T20:21:00`; `DatasetError` se o formato difere."""
    match = _DATE.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise DatasetError("a session date does not have the format 'YYYY/MM/DD (Www) HH:MM'")
    try:
        return datetime.strptime(f"{match[1]} {match[2]}", "%Y/%m/%d %H:%M").isoformat()
    except ValueError as error:
        raise DatasetError("a session date is not a valid calendar date") from error


def load_dataset(
    path: Path,
    *,
    answerable: int = SELECTED_ANSWERABLE,
    abstention: int = SELECTED_ABSTENTION,
) -> Dataset:
    """Lê `path` e devolve as perguntas de qualquer tipo (na ordem do arquivo), o SHA-256 do
    arquivo e `default_ids`: as primeiras `answerable` *knowledge update* sem abstenção e as
    `abstention` primeiras de abstenção. `DatasetError` se o arquivo não serve, se um registro,
    de qualquer tipo, está fora do formato (com a posição) ou se faltam perguntas para o padrão.
    Os padrões são os da D-E5a-3 (18 + 2); só os testes usam outros valores."""
    raw = Path(path).read_bytes()
    try:
        records = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DatasetError("the dataset file is not valid UTF-8 JSON") from error
    if not isinstance(records, list):
        raise DatasetError("the dataset file must hold a JSON list of questions")

    questions: list[Question] = []
    knowledge_update: list[Question] = []
    for position, record in enumerate(records, start=1):
        if not isinstance(record, dict) or "question_type" not in record:
            raise DatasetError(f"record {position} has no question_type")
        question = _question(record, position)
        questions.append(question)
        if record["question_type"] == KNOWLEDGE_UPDATE:
            knowledge_update.append(question)
    plain = [q for q in knowledge_update if not q.abstention]
    abstained = [q for q in knowledge_update if q.abstention]
    if len(plain) < answerable or len(abstained) < abstention:
        raise DatasetError(
            f"the file has {len(plain)} {KNOWLEDGE_UPDATE} questions without abstention and "
            f"{len(abstained)} with abstention; {answerable} and {abstention} are needed"
        )
    return Dataset(
        sha256=hashlib.sha256(raw).hexdigest(),
        questions=tuple(questions),
        default_ids=tuple(q.question_id for q in plain[:answerable] + abstained[:abstention]),
    )


def _question(record: dict, position: int) -> Question:
    missing = [key for key in REQUIRED_KEYS if key not in record]
    if missing:
        raise DatasetError(f"record {position} lacks the keys: {', '.join(missing)}")
    question_id = record["question_id"]
    dates = record["haystack_dates"]
    sessions = record["haystack_sessions"]
    session_ids = record["haystack_session_ids"]
    if not isinstance(question_id, str):
        raise DatasetError(f"record {position}: question_id must be a string")
    if not all(isinstance(value, list) for value in (dates, sessions, session_ids)):
        raise DatasetError(f"record {position}: the haystack fields must be lists")
    if not (len(dates) == len(sessions) == len(session_ids)) or not dates:
        raise DatasetError(
            f"record {position}: haystack_dates, haystack_sessions and haystack_session_ids "
            "must be non-empty lists of the same length"
        )
    for session in sessions:
        _check_turns(session, position)
    iso_dates = [_dated(value, position) for value in dates]
    # `sorted` é estável: datas iguais ficam na ordem do arquivo.
    order = sorted(range(len(sessions)), key=lambda index: iso_dates[index])
    events = []
    for index in order:
        text = session_text(sessions[index])
        if not text:
            raise DatasetError(f"record {position}: session {index + 1} has no user turn")
        events.append(SessionEvent(text, iso_dates[index], f"{SOURCE_PREFIX}{session_ids[index]}"))
    evidence = tuple(
        EvidenceTurn("older" if rank == 0 else "newer", turn["content"])
        for rank, index in enumerate(order)
        for turn in sessions[index]
        if turn.get("has_answer") is True
    )
    return Question(
        question_id=question_id,
        question=str(record["question"]),
        answer=str(record["answer"]),  # há respostas numéricas no arquivo
        question_date=str(record["question_date"]),
        abstention=question_id.endswith(ABSTENTION_SUFFIX),
        events=tuple(events),
        evidence=evidence,
    )


def _check_turns(session: object, position: int) -> None:
    if not isinstance(session, list) or not all(
        isinstance(turn, dict)
        and isinstance(turn.get("role"), str)
        and isinstance(turn.get("content"), str)
        for turn in session
    ):
        raise DatasetError(f"record {position}: a turn lacks a string role or content")


def _dated(value: object, position: int) -> str:
    try:
        return iso_date(value)
    except DatasetError as error:
        raise DatasetError(f"record {position}: {error}") from error


@dataclass(frozen=True)
class Haystack:
    """Distratores sorteados do `_s`: SHA-256 do arquivo e, por `question_id`, os `event`s."""

    sha256: str
    distractors: Mapping[str, tuple[SessionEvent, ...]]  # em ordem de data


def distractor_rng(question_id: str) -> random.Random:
    """Semente do sorteio dos distratores: distinta da do juiz, que usa só o `question_id`."""
    return random.Random(f"{question_id}:distractors")


def load_distractors(path: Path, question_ids: Sequence[str], count: int) -> Haystack:
    """Lê o `_s` em `path` e sorteia `count` distratores para cada pergunta de `question_ids`.

    Candidatas: as sessões da mesma pergunta que não estão em `answer_session_ids` e têm fala do
    usuário, na ordem do arquivo. O sorteio usa `distractor_rng`; as sorteadas voltam à ordem do
    arquivo e depois à ordem de data (estável). `DatasetError` se o arquivo não serve, se uma
    pergunta não está nele ou se tem menos candidatas que `count`. Só as perguntas de
    `question_ids` são validadas."""
    raw = Path(path).read_bytes()
    try:
        records = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DatasetError("the haystack file is not valid UTF-8 JSON") from error
    if not isinstance(records, list):
        raise DatasetError("the haystack file must hold a JSON list of questions")
    wanted = set(question_ids)
    found: dict[str, tuple[int, dict]] = {}
    for position, record in enumerate(records, start=1):
        question_id = record.get("question_id") if isinstance(record, dict) else None
        if isinstance(question_id, str) and question_id in wanted:
            found.setdefault(question_id, (position, record))
    missing = [question_id for question_id in question_ids if question_id not in found]
    if missing:
        raise DatasetError(f"questions not found in the haystack file: {', '.join(missing)}")
    return Haystack(
        sha256=hashlib.sha256(raw).hexdigest(),
        distractors={
            question_id: _draw(*found[question_id], count) for question_id in question_ids
        },
    )


def _draw(position: int, record: dict, count: int) -> tuple[SessionEvent, ...]:
    keys = ("haystack_dates", "haystack_sessions", "haystack_session_ids", "answer_session_ids")
    missing = [key for key in keys if key not in record]
    if missing:
        raise DatasetError(f"haystack record {position} lacks the keys: {', '.join(missing)}")
    dates, sessions, session_ids, evidence_ids = (record[key] for key in keys)
    if not all(isinstance(value, list) for value in (dates, sessions, session_ids, evidence_ids)):
        raise DatasetError(f"haystack record {position}: the haystack fields must be lists")
    if not len(dates) == len(sessions) == len(session_ids):
        raise DatasetError(
            f"haystack record {position}: haystack_dates, haystack_sessions and "
            "haystack_session_ids must have the same length"
        )
    candidates: list[SessionEvent] = []
    for date, session, session_id in zip(dates, sessions, session_ids, strict=True):
        _check_turns(session, position)
        text = session_text(session)
        if session_id in evidence_ids or not text:
            continue
        candidates.append(
            SessionEvent(text, _dated(date, position), f"{SOURCE_PREFIX}{session_id}")
        )
    if len(candidates) < count:
        raise DatasetError(
            f"haystack record {position} has {len(candidates)} candidate distractor sessions; "
            f"{count} are needed"
        )
    chosen = distractor_rng(str(record["question_id"])).sample(range(len(candidates)), count)
    return tuple(sorted((candidates[index] for index in sorted(chosen)), key=_occurred_at))


def _occurred_at(event: SessionEvent) -> str:
    return event.occurred_at
