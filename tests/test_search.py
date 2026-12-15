"""Busca em memória (PRD E9, M9.2.1): termos da consulta, índice FTS5 e ordem por bm25."""

import sqlite3

import pytest

from llm_memory import search
from llm_memory.search import (
    EmptyQueryError,
    SearchError,
    SearchIndex,
    match_expression,
    query_terms,
)


def test_query_terms_are_lowercase_alphanumeric_long_enough_and_not_stopwords():
    text = 'The user, now DRIVES a Toyota-Corolla (2019)! It is "fun" and drives'

    assert query_terms(text) == ["user", "now", "drives", "toyota", "corolla", "2019", "fun"]


def test_match_expression_quotes_each_term_and_joins_them_with_or():
    assert match_expression("Toyota AND (corolla) OR *") == '"toyota" OR "corolla"'


def test_a_query_without_a_valid_term_is_an_explicit_error():
    with pytest.raises(EmptyQueryError, match="no valid term"):
        match_expression("It is on, so we go")
    with SearchIndex([(1, "toyota corolla")]) as index, pytest.raises(EmptyQueryError):
        index.search("the and of", 5)


def test_search_orders_by_bm25_breaks_ties_by_id_and_respects_the_limit():
    documents = [
        (7, "chess"),
        (3, "toyota corolla car"),
        (9, "toyota corolla"),  # mais curto: bm25 melhor que o 3
        (2, "toyota"),
        (5, "toyota"),
    ]
    with SearchIndex(documents) as index:
        assert index.search("toyota corolla", 10) == [9, 3, 2, 5]
        assert index.search("toyota corolla", 2) == [9, 3]
        assert index.search("toyota", 10)[:2] == [2, 5]
        assert index.search("zebra", 10) == []


def test_a_sqlite_without_fts5_fails_loudly(monkeypatch):
    class NoFts5:
        def execute(self, sql):
            raise sqlite3.OperationalError("no such module: fts5")

        def close(self):
            pass

    monkeypatch.setattr(search.sqlite3, "connect", lambda _: NoFts5())

    with pytest.raises(SearchError, match="has no FTS5"):
        SearchIndex([(1, "texto")])
