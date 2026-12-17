"""Recuperação da condição `rag` (PRD E11, M11.2.1, M11.2.2 e M11.2.4): chunking, BM25, RRF e
contexto. Sem rede e sem chave."""

import importlib
import math
import sys

import numpy as np
import pytest
from sklearn.feature_extraction.text import CountVectorizer

from llm_memory.evaluation import rag
from llm_memory.evaluation.answer import estimate_tokens
from llm_memory.evaluation.dataset import SessionEvent
from llm_memory.evaluation.rag import (
    Bm25Index,
    Chunk,
    RagError,
    build_context,
    chunk_events,
    chunk_session,
    dense_scores,
    rank_chunks,
    rrf,
    rrf_scores,
    split_turns,
    top_indexes,
)

DATE = "2023-05-25T20:21:00+00:00"


def event(text, date=DATE):
    return SessionEvent(text, date, "src")


# --- Importar sem o grupo `rag` -------------------------------------------------------------


@pytest.mark.parametrize("module", ["numpy", "sklearn.feature_extraction.text"])
def test_importing_rag_without_the_extra_group_says_to_install_it(monkeypatch, module):
    monkeypatch.delitem(sys.modules, "llm_memory.evaluation.rag")
    monkeypatch.setitem(sys.modules, module, None)
    with pytest.raises(
        ImportError, match=r"optional extra.*llm-memory\[rag\].*missing module"
    ) as info:
        importlib.import_module("llm_memory.evaluation.rag")
    assert isinstance(info.value.__cause__, ImportError)  # a causa não é escondida


# --- M11.2.1: chunking ----------------------------------------------------------------------


def test_turns_start_at_a_role_label_and_blocks_without_one_continue_the_turn():
    text = "User: a\n\nAssistant: b\n\nmore of b\n\nUser: c"
    assert split_turns(text, 0) == ["User: a", "Assistant: b\n\nmore of b", "User: c"]
    assert split_turns("", 0) == []


def test_a_session_text_that_does_not_start_with_a_turn_is_an_error_without_its_content():
    with pytest.raises(RagError, match=r"session 3: text does not start with a User") as info:
        split_turns("secret words", 3)
    assert "secret" not in str(info.value)


def test_whole_turns_are_packed_in_order_with_the_date_prefix_and_the_roles():
    text = "User: " + "a" * 500 + "\n\nAssistant: " + "b" * 500 + "\n\nUser: " + "c" * 500
    chunks = chunk_session(event(text), 2)
    assert [chunk.position for chunk in chunks] == [0, 1]
    assert all(chunk.session == 2 and chunk.date == DATE for chunk in chunks)
    prefix = f"[{DATE}]\n"
    assert chunks[0].text == prefix + "User: " + "a" * 500 + "\n\nAssistant: " + "b" * 500
    assert chunks[1].text == prefix + "User: " + "c" * 500


def test_a_chunk_body_never_passes_1200_characters_and_the_prefix_does_not_count():
    text = "\n\n".join(f"User: {'x' * 94}" for _ in range(30))  # turnos de 100 caracteres
    chunks = chunk_session(event(text), 0)
    prefix = f"[{DATE}]\n"
    bodies = [chunk.text.removeprefix(prefix) for chunk in chunks]
    assert max(len(body) for body in bodies) <= 1200
    assert len(bodies[0]) == 1120  # 11 turnos de 100, separados por 2 (o 12º daria 1.222)
    assert "\n\n".join(bodies) == text


def test_a_long_turn_breaks_by_line_and_each_part_keeps_the_role():
    lines = "\n".join(f"line {n} " + "w" * 590 for n in range(3))  # 3 linhas de 597 caracteres
    chunks = chunk_session(event(f"Assistant: {lines}"), 0)
    bodies = [chunk.text.split("\n", 1)[1] for chunk in chunks]
    assert len(bodies) == 3 and all(len(body) <= 1200 for body in bodies)
    assert [body[:19] for body in bodies] == [f"Assistant: line {n} w" for n in range(3)]


def test_a_long_line_breaks_by_sentence_without_cutting_one_in_the_middle():
    sentences = [f"Sentence {n:03d} ends here." for n in range(100)]  # 2.899 caracteres
    chunks = chunk_session(event("User: " + " ".join(sentences)), 0)
    parts = [chunk.text.split("\n", 1)[1] for chunk in chunks]
    assert len(parts) == 3 and all(len(part) <= 1200 for part in parts)
    assert all(
        part.startswith("User: Sentence ") and part.endswith(" ends here.") for part in parts
    )
    assert " ".join(part.removeprefix("User: ") for part in parts) == " ".join(sentences)


def test_a_turn_without_spaces_is_cut_hard_at_the_limit():
    chunks = chunk_session(event("User: " + "k" * 2500), 0)
    bodies = [chunk.text.split("\n", 1)[1] for chunk in chunks]
    assert all(len(body) <= 1200 and body.startswith("User: k") for body in bodies)
    assert sum(len(body) - len("User: ") for body in bodies) == 2500


def test_chunk_events_numbers_the_sessions_in_order_and_restarts_positions_in_each():
    events = [event("User: one", "2023-01-01T00:00:00+00:00"), event("User: two", DATE)]
    chunks = chunk_events(events)
    assert [(chunk.session, chunk.position, chunk.date) for chunk in chunks] == [
        (0, 0, "2023-01-01T00:00:00+00:00"),
        (1, 0, DATE),
    ]
    assert chunk_events([event("")]) == []


# --- M11.2.2: BM25 (equivalência com o cálculo de referência) e RRF -------------------------

CORPUS = [
    "The cat sat on the mat. Cats like mats.",
    "A dog chased the cat around the garden, and the dog barked.",
    "Quarterly revenue grew while the dog slept; revenue revenue revenue.",
    "Nothing here but the and of to a",  # só *stop words*: tamanho zero depois do filtro
    "Garden tools: rake, hoe, shovel. The garden needs a rake.",
]


def reference_bm25(corpus, query, k1=1.5, b=0.75):
    """BM25 escrito à parte, sobre as contagens do próprio `CountVectorizer`, sem álgebra esparsa:
    idf = ln(1 + (N − df + 0,5) / (df + 0,5)); termo = idf · tf·(k1+1) / (tf + k1·norma), com
    norma = 1 − b + b·dl/avgdl."""
    vectorizer = CountVectorizer(lowercase=True, token_pattern=r"(?u)\b\w+\b", stop_words="english")
    counts = vectorizer.fit_transform(corpus).toarray()
    vocabulary = vectorizer.vocabulary_
    lengths = counts.sum(axis=1)
    average = lengths.sum() / len(corpus)
    terms = {vocabulary[t] for t in set(vectorizer.build_analyzer()(query)) if t in vocabulary}
    scores = []
    for row, length in zip(counts, lengths, strict=True):
        score = 0.0
        for term in terms:
            df = int((counts[:, term] > 0).sum())
            idf = math.log(1 + (len(corpus) - df + 0.5) / (df + 0.5))
            tf = float(row[term])
            score += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / average))
        scores.append(score)
    return scores


@pytest.mark.parametrize(
    "query",
    [
        "cat",
        "The dog and the Cat",
        "garden rake",
        "revenue",
        "dog garden cat revenue rake",
        "zebra",
    ],
)
def test_bm25_scores_equal_the_reference_calculation(query):
    scores = Bm25Index(CORPUS).scores(query)
    assert scores.tolist() == pytest.approx(reference_bm25(CORPUS, query), rel=1e-9, abs=1e-12)


def test_bm25_ranks_the_chunk_with_the_term_more_often_and_unknown_terms_score_zero():
    index = Bm25Index(CORPUS)
    assert top_indexes(index.scores("revenue"), 1) == [2]
    assert not index.scores("zebra").any()
    assert not index.scores("the of").any()  # *stop words* não indexam


def test_chunks_without_indexable_terms_are_an_error_not_a_silent_empty_search():
    with pytest.raises(RagError, match="no indexable terms"):
        Bm25Index(["the and of", "to a"])


def test_the_notebook_parameters_do_not_change():
    assert (rag.CHUNK_CHARS, rag.BM25_K1, rag.BM25_B) == (1200, 1.5, 0.75)
    assert (rag.TOP_PER_SIGNAL, rag.RRF_K, rag.CONTEXT_TOKENS) == (300, 60, 20_000)
    assert (rag.BM25_WEIGHT, rag.DENSE_WEIGHT) == (2.0, 1.0)


def test_top_indexes_orders_by_score_with_ties_in_chunk_order_and_cuts_at_the_count():
    scores = np.array([0.5, 0.9, 0.5, 0.1, 0.9])
    assert top_indexes(scores, 3) == [1, 4, 0]
    assert top_indexes(scores) == [1, 4, 0, 2, 3]


def test_rrf_scores_are_the_hand_calculated_sums_of_weight_over_60_plus_position():
    # a: 2/61; b: 2/62 + 1/61; c: 2/63; d: 1/62
    assert rrf_scores([["a", "b", "c"], ["b", "d"]], [2, 1]) == pytest.approx(
        {"a": 2 / 61, "b": 2 / 62 + 1 / 61, "c": 2 / 63, "d": 1 / 62}
    )
    assert rrf([["a", "b", "c"], ["b", "d"]], [2, 1]) == ["b", "a", "c", "d"]
    # com pesos iguais o 2º da primeira lista (1/62 + 1/61) passa o 1º só dela (1/61)
    assert rrf([["a", "b"], ["b"]], [1, 1]) == ["b", "a"]


def test_rrf_with_one_empty_signal_keeps_the_order_of_the_other():
    assert rrf([[4, 2, 7], []], [2, 1]) == [4, 2, 7]


def test_rrf_with_a_weight_missing_is_an_error():
    with pytest.raises(RagError, match="2 rankings for 1 weights"):
        rrf([[1], [2]], [2])


def test_the_bm25_signal_weighs_twice_the_dense_one_in_the_fusion():
    chunks = [
        Chunk(f"[{DATE}]\n{text}", DATE, 0, position)
        for position, text in enumerate(["alpha only here", "unrelated words", "other text"])
    ]
    # BM25 põe o chunk 0 em 1º; a densa põe o chunk 1 em 1º (o 0 em 2º): 2/61 + 1/62 > 1/61 + 2/62
    vectors = np.array([[0.6, 0.8], [1.0, 0.0], [0.0, 1.0]])
    query = np.array([1.0, 0.0])
    assert rank_chunks("alpha", chunks, vectors, query)[:2] == [0, 1]


def test_dense_scores_are_the_cosines_and_a_shape_mismatch_is_an_error():
    vectors = np.array([[1.0, 0.0], [0.6, 0.8]])
    assert dense_scores(np.array([1.0, 0.0]), vectors).tolist() == pytest.approx([1.0, 0.6])
    with pytest.raises(RagError, match="does not match chunk vectors"):
        dense_scores(np.array([1.0, 0.0, 0.0]), vectors)
    with pytest.raises(RagError, match="2 chunks but 1 vectors"):
        rank_chunks("q", [Chunk("x", DATE, 0, 0)] * 2, vectors[:1], np.array([1.0, 0.0]))


# --- M11.2.4: montagem do contexto ----------------------------------------------------------


def make_chunks(sizes_and_places):
    return [
        Chunk("x" * size, date, session, position)
        for size, date, session, position in sizes_and_places
    ]


def test_the_context_stops_before_the_20000_token_limit():
    chunks = make_chunks([(1000, DATE, 0, n) for n in range(70)])  # 70 mil caracteres, ≈ 23,3 mil
    context = build_context(list(range(70)), chunks)
    assert len(context.chunks) == 59  # 59 chunks + 58 separadores = 59.116 caracteres
    assert context.tokens == estimate_tokens(context.text) <= 20_000
    assert estimate_tokens("\n\n".join(c.text for c in chunks[:60])) > 20_000  # o 60º estoura


def test_the_context_fits_exactly_up_to_the_limit_and_the_first_that_does_not_fit_ends_it():
    chunks = make_chunks([(10, DATE, 0, 0), (10, DATE, 0, 1), (1, DATE, 0, 2)])
    # 10 + 2 + 10 = 22 caracteres = 8 tokens: cabe em 8; o de 1 caractere (25 = 9) não entraria
    assert build_context([0, 1, 2], chunks, max_tokens=8).chunks == tuple(chunks[:2])
    assert build_context([0, 1, 2], chunks, max_tokens=7).chunks == (chunks[0],)
    # o 1º que não cabe (o 2º) encerra, mesmo que o de 1 caractere depois ainda coubesse
    assert build_context([0, 1, 2], chunks, max_tokens=3).chunks == ()


def test_the_context_is_reordered_by_session_date_then_position_with_the_date_prefix():
    early, late = "2023-01-01T00:00:00+00:00", "2023-06-01T00:00:00+00:00"
    chunks = [
        Chunk(f"[{late}]\nlate-0", late, 1, 0),
        Chunk(f"[{early}]\nearly-1", early, 0, 1),
        Chunk(f"[{late}]\nlate-1", late, 1, 1),
        Chunk(f"[{early}]\nearly-0", early, 0, 0),
    ]
    context = build_context([2, 0, 3, 1], chunks)  # ordem da fusão
    assert context.chunks == (chunks[3], chunks[1], chunks[0], chunks[2])
    assert context.text == "\n\n".join(chunk.text for chunk in context.chunks)
    assert context.text.startswith(f"[{early}]\nearly-0")
