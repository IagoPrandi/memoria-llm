"""Conferência literal das `memory` extraídas (PRD E2, §5.5, RF-02 a RF-04): código, sem LLM.

Cada `excerpt` precisa ser substring exata do texto normalizado do `event` (D-E2-2); nada é
corrigido nem comparado de forma aproximada (princípio 2). O resultado diz, por posição, quais
`memory` e quais `excerpts` falharam, para a nova tentativa da M2.3 montar o pedido. Posições e
índices começam em 1, como na mensagem (`memory 2: excerpts 1, 3 are not exact copies`). Nada aqui
repete o texto de um `title`, de um `excerpt` ou de uma `description`.
"""

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from llm_memory.storage.db import normalize_title
from llm_memory.storage.errors import StorageError

MAX_TITLE_CHARS = 300

DESCRIPTION_EMPTY = "description is empty"
DESCRIPTION_FOREIGN_WORDS = "description has words that are not in the excerpts or the title"

_WORD = re.compile(r"[^\W_]+")  # letras (inclusive acentuadas) e dígitos
_MONTHS = [
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
]

# `(title, description, excerpts)` como a saída estruturada do LLM, e como a gravação (§5.6) os
# recebe.
Draft = tuple[str, str, Sequence[str]]
Memory = tuple[str, str, tuple[str, ...]]


@dataclass(frozen=True)
class Refusal:
    """Por que uma `memory` foi recusada; um campo vazio (`None`, `False`, `()`) é o que passou."""

    position: int  # posição da `memory` na lista recebida (a partir de 1)
    title_error: str | None  # regra do `title` violada (sem o texto), ou `None`
    no_excerpts: bool  # lista de `excerpts` vazia
    bad_excerpts: tuple[int, ...]  # índices (a partir de 1) de `excerpt` vazio ou não literal
    description_error: str | None  # regra da `description` violada (sem o texto), ou `None`


@dataclass(frozen=True)
class Verification:
    memories: tuple[Memory, ...]  # `memory` aceitas, com `title`s iguais já unidos
    refusals: tuple[Refusal, ...]  # por posição crescente


def _check_title(title: str) -> tuple[str, str | None]:
    """`(title normalizado, None)` ou `(title, regra violada)`."""
    try:
        normalized = normalize_title(title)
    except StorageError as error:
        return title, str(error)
    if len(normalized) > MAX_TITLE_CHARS:
        return title, f"title has {len(normalized)} characters; the limit is {MAX_TITLE_CHARS}"
    return normalized, None


def _words(text: str) -> list[str]:
    return _WORD.findall(unicodedata.normalize("NFC", text).lower())


def _check_description(description: str, title: str, excerpts: Sequence[str]) -> str | None:
    """Regra violada pela `description` (D-E8-3, D-E8-10) ou `None`.

    Não vazia; toda palavra está nos `excerpts` ou no `title`, salvo a abreviatura de mês (`jan`)
    cujo mês aparece por extenso (`january`). Artigos e verbos de ligação não são conferidos.
    """
    words = _words(description)
    if not words:
        return DESCRIPTION_EMPTY
    known = set(_words(title))
    for excerpt in excerpts:
        known.update(_words(excerpt))
    months = {month[:3] for month in _MONTHS if month in known}
    if any(word not in known and word not in months for word in words):
        return DESCRIPTION_FOREIGN_WORDS
    return None


def verify_memories(text: str, drafts: Sequence[Draft]) -> Verification:
    """Confere `drafts` contra `text` (já normalizado por `normalize_event_text`).

    Uma `memory` é aceita se o `title` passa por `normalize_title` e tem até 300 caracteres, se
    há `excerpts` e se cada um é não vazio e, em NFC, substring exata de `text`. `excerpts`
    repetidos na mesma `memory` viram um. `title`s iguais entre as aceitas viram uma `memory` só,
    na posição da primeira, com a `description` da primeira e a união dos `excerpts` na ordem em
    que apareceram. A `memory` recusada não entra na união.
    """
    accepted: dict[str, tuple[str, list[str]]] = {}
    refusals: list[Refusal] = []
    for position, (title, description, excerpts) in enumerate(drafts, start=1):
        normalized_title, title_error = _check_title(title)
        normalized = [unicodedata.normalize("NFC", excerpt) for excerpt in excerpts]
        bad = tuple(
            index
            for index, excerpt in enumerate(normalized, start=1)
            if not excerpt or excerpt not in text
        )
        no_excerpts = not normalized
        description_error = _check_description(description, title, normalized)
        if title_error is not None or no_excerpts or bad or description_error is not None:
            refusals.append(Refusal(position, title_error, no_excerpts, bad, description_error))
            continue
        _, merged = accepted.setdefault(normalized_title, (description, []))
        for excerpt in normalized:
            if excerpt not in merged:
                merged.append(excerpt)
    return Verification(
        tuple(
            (title, description, tuple(excerpts))
            for title, (description, excerpts) in accepted.items()
        ),
        tuple(refusals),
    )
