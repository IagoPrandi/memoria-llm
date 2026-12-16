"""Busca por palavras nos `head`s (PRD E9, §5.2; D-E9-1): índice FTS5 em memória, montado a cada
operação, e consulta ordenada por bm25.

O índice é um SQLite `:memory:` com uma tabela FTS5; nada vai ao esquema do banco. Cada documento
é um texto arbitrário ligado a um `id` (a `consolidation` indexa `title`, `description`s e
`excerpts` dos `trigger`s; o `reader` reutiliza a API na M9.3, via
`head_documents`). Sem FTS5 a montagem falha com `SearchError`; não há degradação silenciosa.
"""

import re
import sqlite3
from collections.abc import Iterable, Sequence

from llm_memory.storage import Store

MIN_TERM_LENGTH = 3

# Palavras vazias do inglês (o texto das `memory`s é inglês), em minúsculas e já com 3 ou mais
# letras: as menores nunca viram termo.
STOPWORDS = frozenset(
    {
        "the", "and", "for", "are", "was", "were", "has", "have", "had", "his", "her", "its",
        "she", "him", "you", "your", "our", "their", "this", "that", "these", "those", "with",
        "from", "into", "onto", "about", "than", "then", "also", "but", "not", "can", "will",
        "would", "could", "should", "been", "being", "does", "did", "who", "whom", "what",
        "when", "where", "which", "while", "they", "them", "there", "here", "just", "very",
        "some", "any", "all", "out", "off", "over", "under",
    }
)  # fmt: skip

_WORD = re.compile(r"[^\W_]+")


class SearchError(RuntimeError):
    """O índice FTS5 não pôde ser montado (FTS5 ausente no SQLite desta instalação)."""


class EmptyQueryError(ValueError):
    """A consulta não tem nenhum termo válido (só palavras vazias ou curtas demais)."""


def query_terms(text: str) -> list[str]:
    """Os termos de `text`: minúsculas, alfanuméricos, 3 ou mais letras, sem palavras vazias; sem
    repetição, na ordem em que aparecem."""
    seen: dict[str, None] = {}
    for word in _WORD.findall(text.lower()):
        if len(word) >= MIN_TERM_LENGTH and word not in STOPWORDS:
            seen.setdefault(word)
    return list(seen)


def match_expression(text: str) -> str:
    """A consulta FTS5: cada termo entre aspas, unidos por `OR`. `EmptyQueryError` sem termo."""
    terms = query_terms(text)
    if not terms:
        raise EmptyQueryError("the query has no valid term")
    return " OR ".join(f'"{term}"' for term in terms)


def head_documents(store: Store, heads: Sequence[tuple[int, str]]) -> list[tuple[int, str]]:
    """Documento de cada `head` de `heads` (`(id, title)`): `title`, `description`s e `excerpts`
    dos seus `trigger`s. Base do índice da `consolidation` e do `search_heads` (M9.2, M9.3)."""
    triggers = store.head_triggers()
    documents = []
    for id_, title in heads:
        parts = [title]
        for trigger in triggers.get(id_, ()):
            parts.append(trigger.description)
            parts.extend(trigger.excerpts)
        documents.append((id_, "\n".join(parts)))
    return documents


class SearchIndex:
    """Índice FTS5 em memória de `(id, documento)`; fechar com `close()` ou como gerenciador."""

    def __init__(self, documents: Iterable[tuple[int, str]]) -> None:
        self._conn = sqlite3.connect(":memory:")
        try:
            self._conn.execute("CREATE VIRTUAL TABLE docs USING fts5(body)")
        except sqlite3.OperationalError as error:
            self._conn.close()
            raise SearchError(f"SQLite {sqlite3.sqlite_version} has no FTS5: {error}") from error
        self._conn.executemany("INSERT INTO docs (rowid, body) VALUES (?, ?)", documents)

    def search(self, text: str, limit: int) -> list[int]:
        """Os `id`s dos `limit` primeiros documentos por bm25 para os termos de `text` (empate:
        menor `id`). `EmptyQueryError` se `text` não tem termo válido."""
        rows = self._conn.execute(
            "SELECT rowid FROM docs WHERE docs MATCH ? ORDER BY bm25(docs), rowid LIMIT ?",
            (match_expression(text), limit),
        )
        return [row[0] for row in rows]

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "SearchIndex":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
