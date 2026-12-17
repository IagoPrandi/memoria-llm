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
    matching_indexes,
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


def test_a_round_up_to_2000_characters_is_one_whole_chunk_with_user_and_assistant():
    text = "User: " + "a" * 500 + "\n\nAssistant: " + "b" * 500 + "\n\nUser: " + "c" * 500
    chunks = chunk_session(event(text), 2)
    assert [chunk.position for chunk in chunks] == [0, 1]
    assert all(chunk.session == 2 and chunk.date == DATE for chunk in chunks)
    prefix = f"[{DATE}]\n"
    assert chunks[0].text == prefix + "User: " + "a" * 500 + "\n\nAssistant: " + "b" * 500
    assert chunks[1].text == prefix + "User: " + "c" * 500


def test_a_round_with_several_assistant_turns_stays_together_and_every_user_turn_opens_one():
    text = "User: q1\n\nAssistant: a1\n\nAssistant: a2\n\nUser: q2\n\nAssistant: a3"
    bodies = [chunk.text.split("\n", 1)[1] for chunk in chunk_session(event(text), 0)]
    assert bodies == ["User: q1\n\nAssistant: a1\n\nAssistant: a2", "User: q2\n\nAssistant: a3"]


def test_assistant_turns_before_the_first_user_turn_form_a_round_of_their_own():
    text = "Assistant: hello\n\nAssistant: still me\n\nUser: q\n\nAssistant: a"
    bodies = [chunk.text.split("\n", 1)[1] for chunk in chunk_session(event(text), 0)]
    assert bodies == ["Assistant: hello\n\nAssistant: still me", "User: q\n\nAssistant: a"]


def test_a_round_over_2000_characters_splits_and_every_part_starts_with_the_user_turn():
    paragraphs = [f"paragraph {n} " + "w" * 1000 for n in range(5)]  # 5 parágrafos de 1.012
    chunks = chunk_session(event("User: question?\n\nAssistant: " + "\n\n".join(paragraphs)), 0)
    bodies = [chunk.text.split("\n", 1)[1] for chunk in chunks]
    assert len(bodies) == 5  # 1.012 + 2 + 1.012 passa de 2.000 - len(cabeçalho) - 2: um por parte
    assert all(len(body) <= rag.ROUND_CHARS for body in bodies)
    assert all(body.startswith("User: question?\n\n") for body in bodies)
    assert bodies[0].split("\n\n", 1)[1] == "Assistant: " + paragraphs[0]
    assert [body.split("\n\n", 1)[1] for body in bodies[1:]] == paragraphs[1:]


def test_the_recursive_split_goes_down_a_level_only_for_the_piece_over_the_limit():
    short, long_line = "s" * 300, " ".join(f"Sentence {n:02d} ends here." for n in range(20))
    text = f"{short}\n\n{long_line}\n\n{short}"  # o parágrafo do meio tem 463 e passa de 300
    parts = rag.split_recursive(text, 300)
    assert parts[0] == short and parts[-1] == short  # parágrafos curtos intactos
    assert " ".join(parts[1:-1]) == long_line  # o do meio desceu a frases
    assert all(len(part) <= 300 for part in parts)
    sentences = rag.split_recursive("A" * 5 + ". " + "B" * 5 + ". " + "C" * 5 + ".", 14)
    assert sentences == ["AAAAA. BBBBB.", "CCCCC."]


def test_small_neighbouring_pieces_are_merged_up_to_the_limit():
    parts = rag.split_recursive("\n\n".join(["x" * 100] * 7), 350)
    assert [len(part) for part in parts] == [304, 304, 100]  # 3 + 3 + 1 peças


def test_a_text_without_any_separator_is_cut_hard_at_the_limit_only_as_the_last_resort():
    assert rag.split_recursive("k" * 25, 10) == ["k" * 10, "k" * 10, "k" * 5]


def test_a_user_turn_over_400_characters_is_shortened_in_the_header_and_whole_in_the_body():
    user = "User: " + "u" * 600
    assistant = "Assistant: " + "\n\n".join(["r" * 900] * 3)
    chunks = chunk_session(event(f"{user}\n\n{assistant}"), 0)
    bodies = [chunk.text.split("\n", 1)[1] for chunk in chunks]
    header = user[:400] + "…"
    assert all(body.startswith(header + "\n\n") for body in bodies)
    assert all(len(body) <= rag.ROUND_CHARS for body in bodies)
    assert bodies[0].removeprefix(header + "\n\n").startswith(user)  # inteiro, no corpo
    assert sum(body.count("u" * 600) for body in bodies) == 1


def test_a_long_round_without_a_user_turn_is_divided_without_a_header():
    text = "Assistant: " + "\n\n".join(["z" * 1500] * 2)
    bodies = [chunk.text.split("\n", 1)[1] for chunk in chunk_session(event(text), 0)]
    assert bodies == ["Assistant: " + "z" * 1500, "z" * 1500]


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
    assert (rag.ROUND_CHARS, rag.BM25_K1, rag.BM25_B) == (2000, 1.5, 0.75)
    assert (rag.TOP_PER_SIGNAL, rag.RRF_K, rag.CONTEXT_TOKENS) == (300, 60, 20_000)
    assert (rag.BM25_WEIGHT, rag.DENSE_WEIGHT) == (2.0, 1.0)


def test_top_indexes_orders_by_score_with_ties_in_chunk_order_and_cuts_at_the_count():
    scores = np.array([0.5, 0.9, 0.5, 0.1, 0.9])
    assert top_indexes(scores, 3) == [1, 4, 0]
    assert top_indexes(scores) == [1, 4, 0, 2, 3]


def test_the_bm25_list_keeps_only_chunks_with_a_positive_score_in_score_order():
    scores = np.array([0.0, 0.5, 0.9, 0.0, 0.5])
    assert matching_indexes(scores) == [2, 1, 4]  # empate (1 e 4) na ordem dos chunks
    assert matching_indexes(scores, 2) == [2, 1]
    assert matching_indexes(np.zeros(3)) == []


def test_a_question_with_no_term_in_any_chunk_ranks_by_the_dense_signal_alone():
    chunks = [
        Chunk(f"[{DATE}]\n{text}", DATE, 0, n) for n, text in enumerate(["aa bb", "cc dd", "ee"])
    ]
    vectors = np.array([[0.0, 1.0], [0.6, 0.8], [1.0, 0.0]])
    assert rank_chunks("zebra", chunks, vectors, np.array([1.0, 0.0])) == [2, 1, 0]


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
