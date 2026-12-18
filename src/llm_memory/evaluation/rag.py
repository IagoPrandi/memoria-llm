"""Recuperação da condição `rag` (PRD E11, §5.2 passos 2 a 6): *chunking*, BM25, RRF e contexto.

Porta do notebook `rag_organizado` a lógica de `bm25_all` e `rrf_chunks` (o *chunking* é por
rodada, D-E11-4), sem a infraestrutura (sem Postgres): a busca densa é um cosseno exato em
memória (D-E11-6) e os *embeddings* vêm do `embeddings.Embedder`. Os parâmetros do notebook não
mudam (§4).
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

try:
    import numpy as np
    from sklearn.feature_extraction.text import CountVectorizer
except ImportError as exc:
    raise ImportError(
        "the 'rag' condition needs the optional extra: install it with `uv sync --extra rag` "
        f"(or `pip install 'llm-memory[rag]'`); missing module: {exc.name}"
    ) from exc

from llm_memory.evaluation.answer import tokens_for_chars
from llm_memory.evaluation.dataset import SessionEvent

ROUND_CHARS = 2000  # D-E11-4: rodada maior que isto passa pelo divisor recursivo
USER_HEADER_CHARS = 400  # turno do usuário repetido em cada parte de uma rodada dividida
SEPARATORS = ("\n\n", "\n", r"(?<=[.!?])\s+", r"\s+")
USER_PREFIX = "User: "
BM25_K1 = 1.5
BM25_B = 0.75
TOP_PER_SIGNAL = 300
RRF_K = 60
BM25_WEIGHT = 2.0  # RRF 2:1, BM25 : densa
DENSE_WEIGHT = 1.0
CONTEXT_TOKENS = 20_000  # D-E11-5
CHUNK_SEPARATOR = "\n\n"
ROLE_PREFIXES = ("User: ", "Assistant: ")


class RagError(ValueError):
    """Entrada fora do formato da recuperação; a mensagem não cita conteúdo do arquivo de dados."""


@dataclass(frozen=True)
class Chunk:
    """Trecho de uma sessão. `text` leva o prefixo `[data]` e é o que se indexa e se mostra ao
    leitor; `session` e `position` (do chunk na sessão) ordenam o contexto (passo 6)."""

    text: str
    date: str
    session: int
    position: int


@dataclass(frozen=True)
class Context:
    """Contexto do leitor (passo 6): o texto, os chunks usados em ordem de leitura e os *tokens*."""

    text: str
    chunks: tuple[Chunk, ...]
    tokens: int


def split_turns(text: str, session: int) -> list[str]:
    """Turnos do `text` de uma sessão: cada um começa em `User: ` ou `Assistant: ` depois de uma
    linha em branco; um bloco sem rótulo é continuação do turno anterior (o conteúdo pode ter
    linhas em branco). Texto vazio não tem turnos; primeiro bloco sem rótulo é `RagError`."""
    if not text:
        return []
    turns: list[str] = []
    for block in text.split("\n\n"):
        if block.startswith(ROLE_PREFIXES):
            turns.append(block)
        elif turns:
            turns[-1] = f"{turns[-1]}\n\n{block}"
        else:
            raise RagError(
                f"session {session}: text does not start with a User: or Assistant: turn"
            )
    return turns


def split_rounds(turns: Sequence[str]) -> list[list[str]]:
    """Rodadas: um turno `User: ` e os `Assistant: ` que o seguem, até o próximo `User: `; turnos
    antes do primeiro `User: ` formam uma rodada própria."""
    rounds: list[list[str]] = []
    for turn in turns:
        if turn.startswith(USER_PREFIX) or not rounds:
            rounds.append([])
        rounds[-1].append(turn)
    return rounds


def split_recursive(text: str, limit: int, separators: Sequence[str] = SEPARATORS) -> list[str]:
    """Divisor recursivo: tenta o separador mais estrutural, só desce ao próximo para a peça que
    passa de `limit`, junta peças vizinhas pequenas até o limite; corte duro só sem separador."""
    if len(text) <= limit:
        return [text]
    if not separators:
        return [text[start : start + limit] for start in range(0, len(text), limit)]
    separator, deeper = separators[0], separators[1:]
    parts = [part for part in re.split(separator, text) if part.strip()]
    if len(parts) == 1:
        return split_recursive(text, limit, deeper)
    joiner = separator if separator in ("\n\n", "\n") else " "
    merged: list[str] = []
    current = ""
    for part in parts:
        for piece in split_recursive(part, limit, deeper):
            if current and len(current) + len(joiner) + len(piece) > limit:
                merged.append(current)
                current = piece
            else:
                current = f"{current}{joiner}{piece}" if current else piece
    if current:
        merged.append(current)
    return merged


def _round_bodies(turns: Sequence[str], limit: int) -> list[str]:
    """Corpos dos chunks de uma rodada: ela inteira, ou, se passa de `limit`, partes que repetem
    o turno do usuário (até `USER_HEADER_CHARS`; maior que isso, o início e `…`, e o turno inteiro
    vai para o corpo a dividir)."""
    body = "\n\n".join(turns)
    if len(body) <= limit:
        return [body]
    user = turns[0] if turns[0].startswith(USER_PREFIX) else ""
    header = user if len(user) <= USER_HEADER_CHARS else user[:USER_HEADER_CHARS] + "…"
    rest = "\n\n".join(turns[1:]) if user else body
    if len(user) > USER_HEADER_CHARS:
        rest = f"{user}\n\n{rest}"
    room = limit - len(header) - len("\n\n")
    return [f"{header}\n\n{part}" if header else part for part in split_recursive(rest, room)]


def chunk_session(event: SessionEvent, session: int, limit: int = ROUND_CHARS) -> list[Chunk]:
    """Chunks de uma sessão (D-E11-4): uma rodada por chunk, ou, se ela passa de `limit`
    caracteres, as partes do divisor recursivo; o prefixo `[data da sessão]` não conta no limite."""
    bodies = [
        body
        for turns in split_rounds(split_turns(event.text, session))
        for body in _round_bodies(turns, limit)
    ]
    return [
        Chunk(f"[{event.occurred_at}]\n{body}", event.occurred_at, session, position)
        for position, body in enumerate(bodies)
    ]


def chunk_events(events: Sequence[SessionEvent], limit: int = ROUND_CHARS) -> list[Chunk]:
    """Chunks de todas as sessões da pergunta, na ordem das sessões."""
    return [
        chunk for index, event in enumerate(events) for chunk in chunk_session(event, index, limit)
    ]


class Bm25Index:
    """BM25 (k1 = 1,5, b = 0,75) sobre os chunks da pergunta, como `bm25_all` do notebook."""

    def __init__(self, texts: Sequence[str]) -> None:
        self._vectorizer = CountVectorizer(
            lowercase=True, token_pattern=r"(?u)\b\w+\b", stop_words="english"
        )
        try:
            counts = self._vectorizer.fit_transform(texts).tocsr()
        except ValueError as exc:
            raise RagError("the chunks have no indexable terms") from exc
        documents = counts.shape[0]
        containing = np.asarray((counts > 0).sum(axis=0)).ravel()
        self._idf = np.log(1 + (documents - containing + 0.5) / (containing + 0.5))
        lengths = np.asarray(counts.sum(axis=1)).ravel()
        weights = counts.copy()
        row_of = np.repeat(np.arange(documents), np.diff(weights.indptr))
        norm = 1 - BM25_B + BM25_B * lengths[row_of] / lengths.mean()
        weights.data = weights.data * (BM25_K1 + 1) / (weights.data + BM25_K1 * norm)
        self._weights = weights.tocsc()
        self._documents = documents

    def scores(self, query: str) -> np.ndarray:
        """Score BM25 de todos os chunks para a `query` (cada termo conta uma vez)."""
        vocabulary = self._vectorizer.vocabulary_
        columns = [
            vocabulary[term]
            for term in set(self._vectorizer.build_analyzer()(query))
            if term in vocabulary
        ]
        if not columns:
            return np.zeros(self._documents)
        return np.asarray(self._weights[:, columns] @ self._idf[columns]).ravel()


def top_indexes(scores: np.ndarray, count: int = TOP_PER_SIGNAL) -> list[int]:
    """Índices dos `count` maiores scores, do melhor ao pior; empate fica na ordem dos chunks."""
    return [int(index) for index in np.argsort(-scores, kind="stable")[:count]]


def matching_indexes(scores: np.ndarray, count: int = TOP_PER_SIGNAL) -> list[int]:
    """Como `top_indexes`, só com os chunks de score > 0 (D-E11-15); sem nenhum, lista vazia."""
    return [index for index in top_indexes(scores, count) if scores[index] > 0]


def dense_scores(query_vector: np.ndarray, chunk_vectors: np.ndarray) -> np.ndarray:
    """Cosseno exato (os vetores já são unitários) entre a pergunta e cada chunk (D-E11-6)."""
    if chunk_vectors.ndim != 2 or query_vector.shape != (chunk_vectors.shape[1],):
        raise RagError(
            f"query vector {query_vector.shape} does not match chunk vectors {chunk_vectors.shape}"
        )
    return chunk_vectors @ query_vector


def rrf_scores(
    rankings: Sequence[Sequence[int]], weights: Sequence[float], constant: int = RRF_K
) -> dict[int, float]:
    """RRF no nível de chunk: score = Σ peso / (constante + posição), com a posição contada de 1."""
    if len(rankings) != len(weights):
        raise RagError(f"{len(rankings)} rankings for {len(weights)} weights")
    scores: dict[int, float] = {}
    for weight, ranking in zip(weights, rankings, strict=True):
        for position, index in enumerate(ranking, 1):
            scores[index] = scores.get(index, 0.0) + weight / (constant + position)
    return scores


def rrf(
    rankings: Sequence[Sequence[int]], weights: Sequence[float], constant: int = RRF_K
) -> list[int]:
    """Chunks do maior ao menor score do RRF; empate fica na ordem em que o chunk apareceu."""
    scores = rrf_scores(rankings, weights, constant)
    return sorted(scores, key=lambda index: scores[index], reverse=True)


def rank_chunks(
    question: str,
    chunks: Sequence[Chunk],
    chunk_vectors: np.ndarray,
    query_vector: np.ndarray,
) -> list[int]:
    """Passos 3 a 5: BM25 (só score > 0, D-E11-15) e densa (300 melhores cada) fundidos por RRF 2:1;
    índices dos chunks, do mais relevante ao menos."""
    if len(chunks) != len(chunk_vectors):
        raise RagError(f"{len(chunks)} chunks but {len(chunk_vectors)} vectors")
    bm25 = matching_indexes(Bm25Index([chunk.text for chunk in chunks]).scores(question))
    dense = top_indexes(dense_scores(query_vector, chunk_vectors))
    return rrf([bm25, dense], [BM25_WEIGHT, DENSE_WEIGHT])


def build_context(
    ranking: Sequence[int], chunks: Sequence[Chunk], max_tokens: int = CONTEXT_TOKENS
) -> Context:
    """Passo 6 (D-E11-5): do topo do `ranking`, chunks enquanto o contexto couber em `max_tokens`
    (estimativa `tokens_for_chars`); o primeiro que não cabe encerra. O contexto sai reordenado por
    data da sessão e posição na sessão, cada chunk com o prefixo de data."""
    chosen: list[Chunk] = []
    size = 0
    for index in ranking:
        chunk = chunks[index]
        extra = len(chunk.text) + (len(CHUNK_SEPARATOR) if chosen else 0)
        if tokens_for_chars(size + extra) > max_tokens:
            break
        chosen.append(chunk)
        size += extra
    ordered = tuple(sorted(chosen, key=lambda chunk: (chunk.date, chunk.session, chunk.position)))
    text = CHUNK_SEPARATOR.join(chunk.text for chunk in ordered)
    return Context(text=text, chunks=ordered, tokens=tokens_for_chars(len(text)))
