"""Conjunto da E5a/E5b/E6/E7: perguntas do LongMemEval (PRD E5a, §5.3, D-E5a-3, D-E5a-4; PRD E5b,
§5.3, D-E5b-2; PRD E7, D-E7-5).

`load_dataset` lê o arquivo por partes (M9.4.1: decodificação incremental da lista JSON, com o
SHA-256 calculado no mesmo passo), valida todos os registros e devolve as perguntas pedidas e as da
seleção padrão da D-E5a-3 (`default_ids`, só *knowledge update*), na ordem do arquivo. Cada
pergunta vira um objeto imutável com os `event`s (por padrão só as falas do usuário; com
`full_sessions`, as sessões inteiras, D-E9-9; com `sample_sessions`, a amostra da D-E9-13; sempre
na ordem das datas) e a evidência que o juiz usa. `load_distractors` (E6, M6.4, §5.5, D-E6-8)
lê o `_s` e sorteia, por pergunta, sessões distratoras (sem as de evidência e sem as que não
têm fala do usuário).
Nenhuma mensagem de erro traz conteúdo do arquivo: só posições, chaves e contagens.
"""

import codecs
import hashlib
import json
import random
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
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
READ_CHUNK = 1 << 20  # bytes por leitura; cresce quando um registro é maior que o bloco
MAX_RECORD = (
    1 << 28
)  # caracteres de um registro: acima disso o arquivo é recusado, sem estourar a memória
ROLE_LABELS = {"user": "User", "assistant": "Assistant"}  # D-E9-9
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
    question_type: str = ""  # `question_type` do registro (M11.3: o resumo agrupa por ele)


@dataclass(frozen=True)
class Dataset:
    sha256: str  # do arquivo lido, byte a byte
    questions: tuple[Question, ...]  # só as pedidas e as de `default_ids`, na ordem do arquivo
    default_ids: tuple[str, ...]  # D-E5a-3, só *knowledge update*: respondíveis e depois `_abs`
    full_sessions: bool = False  # `event`s com as sessões inteiras (D-E9-9)
    sample_sessions: int | None = None  # N da amostra de sessões por pergunta (D-E9-13)


def session_text(turns: list[dict]) -> str:
    """Texto do `event`: só os turnos `user`, na ordem, separados por linha em branco."""
    return "\n\n".join(turn["content"] for turn in turns if turn["role"] == "user")


def full_session_text(turns: list[dict]) -> str:
    """Texto do `event` com a sessão inteira (D-E9-9): `User: …` ou `Assistant: …` por turno, na
    ordem, separados por linha em branco. `DatasetError` para outro papel (sem citar o conteúdo)."""
    lines = []
    for turn in turns:
        label = ROLE_LABELS.get(turn["role"])
        if label is None:
            raise DatasetError("a turn has a role other than user or assistant")
        lines.append(f"{label}: {turn['content']}")
    return "\n\n".join(lines)


def sample_rng(question_id: str) -> random.Random:
    """Semente do sorteio da amostra (D-E9-13): só depende do `question_id`, estável entre
    execuções e plataformas (`random.Random` com `str` usa SHA-512, não `hash()`)."""
    return random.Random(f"{question_id}:sample")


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
    question_ids: Sequence[str] = (),
    full_sessions: bool = False,
    sample_sessions: int | None = None,
) -> Dataset:
    """Lê `path` por partes e devolve o SHA-256 do arquivo inteiro, `default_ids` (as primeiras
    `answerable` *knowledge update* sem abstenção e as `abstention` primeiras de abstenção) e só as
    perguntas de `question_ids` e as de `default_ids`, na ordem do arquivo. Todo registro, de
    qualquer tipo, é validado. `full_sessions` e `sample_sessions` valem para as perguntas
    guardadas (§5.5). `DatasetError` se o arquivo não serve, se um registro está fora do formato
    (com a posição), se faltam perguntas para o padrão ou se a amostra não cabe. Os padrões são
    os da D-E5a-3 (18 + 2); só os testes usam outros valores."""
    if sample_sessions is not None and (
        isinstance(sample_sessions, bool)
        or not isinstance(sample_sessions, int)
        or sample_sessions < 1
    ):
        raise DatasetError("--sample-sessions must be a positive whole number")
    requested = set(question_ids)
    hasher = hashlib.sha256()
    kept: list[Question] = []
    plain = abstained = 0  # *knowledge update* vistas, sem e com abstenção
    default_ids: list[str] = []
    for position, record in enumerate(_records(Path(path), hasher.update), start=1):
        if not isinstance(record, dict) or "question_type" not in record:
            raise DatasetError(f"record {position} has no question_type")
        question_id = record.get("question_id")
        in_default = False
        if record["question_type"] == KNOWLEDGE_UPDATE and isinstance(question_id, str):
            if question_id.endswith(ABSTENTION_SUFFIX):
                abstained += 1
                in_default = abstained <= abstention
            else:
                plain += 1
                in_default = plain <= answerable
        keep = in_default or (isinstance(question_id, str) and question_id in requested)
        question = _question(
            record,
            position,
            full_sessions=full_sessions,
            sample_sessions=sample_sessions if keep else None,
        )
        if keep:
            kept.append(question)
        if in_default:
            default_ids.append(question_id)
    if plain < answerable or abstained < abstention:
        raise DatasetError(
            f"the file has {plain} {KNOWLEDGE_UPDATE} questions without abstention and "
            f"{abstained} with abstention; {answerable} and {abstention} are needed"
        )
    # Padrão: respondíveis e depois `_abs`, cada grupo na ordem do arquivo.
    default_ids.sort(key=lambda question_id: question_id.endswith(ABSTENTION_SUFFIX))
    return Dataset(
        sha256=hasher.hexdigest(),
        questions=tuple(kept),
        default_ids=tuple(default_ids),
        full_sessions=full_sessions,
        sample_sessions=sample_sessions,
    )


def _records(path: Path, update: Callable[[bytes], object]) -> Iterator[object]:
    """Registros da lista JSON de `path`, um a um (`json.JSONDecoder.raw_decode` sobre blocos);
    `update` recebe o arquivo inteiro, byte a byte, até o fim. `DatasetError` se não é UTF-8 JSON
    ou não é uma lista. Só o bloco corrente e o registro corrente ficam em memória."""
    decoder = json.JSONDecoder()
    text = codecs.getincrementaldecoder("utf-8")()
    buffer = ""
    cursor = 0
    finished = False

    def invalid() -> DatasetError:
        return DatasetError("the dataset file is not valid UTF-8 JSON")

    with path.open("rb") as handle:

        def more() -> bool:
            """Lê mais um bloco para `buffer`; `False` no fim do arquivo."""
            nonlocal buffer, cursor, finished
            if finished:
                return False
            data = handle.read(max(READ_CHUNK, len(buffer) - cursor))  # dobra com o registro
            update(data)
            try:
                decoded = text.decode(data, final=not data)
            except UnicodeDecodeError as error:
                raise invalid() from error
            buffer = buffer[cursor:] + decoded
            cursor = 0
            finished = not data
            return bool(data)

        def skip_whitespace() -> str:
            """Pula espaços e devolve o próximo caractere ('' no fim do arquivo)."""
            nonlocal cursor
            while True:
                while cursor < len(buffer) and buffer[cursor] in " \t\n\r":
                    cursor += 1
                if cursor < len(buffer):
                    return buffer[cursor]
                if not more():
                    return ""

        if skip_whitespace() != "[":
            while more():  # não é uma lista: o arquivo todo decide entre inválido e não-lista
                pass
            try:
                json.loads(buffer[cursor:])
            except json.JSONDecodeError as error:
                raise invalid() from error
            raise DatasetError("the dataset file must hold a JSON list of questions")
        cursor += 1

        def read_record() -> object:
            """Decodifica o registro em `cursor`, lendo mais blocos se ele ainda não fecha."""
            nonlocal cursor
            while True:
                try:
                    record, end = decoder.raw_decode(buffer, cursor)
                except json.JSONDecodeError as error:
                    if len(buffer) - cursor > MAX_RECORD or not more():
                        raise DatasetError(
                            "the dataset file is not valid UTF-8 JSON "
                            f"(or a record is above {MAX_RECORD} characters)"
                        ) from error
                else:
                    cursor = end
                    return record

        if skip_whitespace() != "]":  # lista não vazia
            while True:
                yield read_record()
                character = skip_whitespace()
                if character == "]":
                    break
                if character != ",":
                    raise invalid()
                cursor += 1
                if skip_whitespace() in ("", "]"):  # vírgula sem registro depois
                    raise invalid()
        cursor += 1
        if skip_whitespace() != "":  # depois da lista só espaços; ler até o fim fecha o SHA-256
            raise invalid()


def _question(
    record: dict,
    position: int,
    *,
    full_sessions: bool = False,
    sample_sessions: int | None = None,
) -> Question:
    missing = [key for key in REQUIRED_KEYS if key not in record]
    if missing:
        raise DatasetError(f"record {position} lacks the keys: {', '.join(missing)}")
    question_id = record["question_id"]
    dates = record["haystack_dates"]
    sessions = record["haystack_sessions"]
    session_ids = record["haystack_session_ids"]
    if not isinstance(question_id, str):
        raise DatasetError(f"record {position}: question_id must be a string")
    question_type = record.get("question_type")
    if not isinstance(question_type, str) or not question_type:
        raise DatasetError(f"record {position}: question_type must be a non-empty string")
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
    texts = {}
    for index in order:
        try:
            texts[index] = (full_session_text if full_sessions else session_text)(sessions[index])
        except DatasetError as error:
            raise DatasetError(f"record {position}: {error}") from error
        if not texts[index]:
            raise DatasetError(f"record {position}: session {index + 1} has no user turn")
    if sample_sessions is not None:
        chosen = set(_sample(record, position, session_ids, sample_sessions))
        order = [index for index in order if index in chosen]
    events = tuple(
        SessionEvent(texts[index], iso_dates[index], f"{SOURCE_PREFIX}{session_ids[index]}")
        for index in order
    )
    # `older` é a primeira sessão de evidência (`answer_session_ids`) na ordem de data: na *oracle*,
    # onde todas as sessões são de evidência, é a primeira sessão (como antes da E9); no `_m` e com
    # amostra, a primeira sessão do arquivo pode não ser de evidência. Sem a chave, vale a primeira.
    answer_ids = _answer_ids(record, position)
    # M9.6 (D-E9-17): sem `answer_session_ids`, `older` cairia na 1.ª sessão do arquivo, sem aviso
    if full_sessions and answer_ids is None:
        raise DatasetError(f"record {position} lacks the keys: answer_session_ids")
    evidence_sessions = [
        index for index in order if answer_ids is None or session_ids[index] in answer_ids
    ]
    evidence = tuple(
        EvidenceTurn("older" if rank == 0 else "newer", turn["content"])
        for rank, index in enumerate(evidence_sessions)
        for turn in sessions[index]
        if turn.get("has_answer") is True
    )
    return Question(
        question_id=question_id,
        question=str(record["question"]),
        answer=str(record["answer"]),  # há respostas numéricas no arquivo
        question_date=str(record["question_date"]),
        abstention=question_id.endswith(ABSTENTION_SUFFIX),
        events=events,
        evidence=evidence,
        question_type=question_type,
    )


def _answer_ids(record: dict, position: int) -> set[str] | None:
    """`answer_session_ids` como conjunto; `None` se a chave falta. `DatasetError` se não é uma
    lista de textos."""
    if "answer_session_ids" not in record:
        return None
    value = record["answer_session_ids"]
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise DatasetError(f"record {position}: answer_session_ids must be a list of strings")
    return set(value)


def _sample(record: dict, position: int, session_ids: list, count: int) -> list[int]:
    """Índices (no arquivo) das sessões da amostra (D-E9-13): todas as de `answer_session_ids`
    mais as demais sorteadas com `sample_rng` até `count` (ou todas, se há menos)."""
    answer_ids = _answer_ids(record, position)
    if answer_ids is None:
        raise DatasetError(f"record {position} lacks the keys: answer_session_ids")
    if not answer_ids:
        raise DatasetError(f"record {position}: answer_session_ids must be a non-empty list")
    wanted = answer_ids
    evidence = [
        index
        for index, value in enumerate(session_ids)
        if isinstance(value, str) and value in wanted
    ]
    if {session_ids[index] for index in evidence} != wanted:
        raise DatasetError(f"record {position}: an answer session is not in the haystack")
    if count < len(evidence):
        raise DatasetError(
            f"record {position} has {len(evidence)} evidence sessions, more than the "
            f"--sample-sessions limit of {count}"
        )
    chosen = set(evidence)
    others = [index for index in range(len(session_ids)) if index not in chosen]
    drawn = sample_rng(str(record["question_id"])).sample(
        others, min(count - len(evidence), len(others))
    )
    return [*evidence, *drawn]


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
