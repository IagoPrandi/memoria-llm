"""Nome de arquivo de um `head` (PRD E1, §5.5; RF-16, RNF-04; D-E1-4).

O `title` verdadeiro fica no frontmatter do `.md`; o nome do arquivo é só um rótulo legível e
**nunca** decide `collision` (quem decide é o `title` exato, em NFC). Por isso o nome é perdido de
propósito: caracteres proibidos viram `_`, tudo vai para minúsculas, espaços viram `-` e o corte em
100 unidades UTF-16 pode fazer `title`s diferentes darem o mesmo `stem`. A criação exclusiva
(`os.link`, M1.4) resolve o conflito com o sufixo ` (<id>)`, que mantém o espaço: um `stem` nunca
tem espaço, então `<stem> (<id>).md` nunca coincide com o nome natural de outro `title`.

Regras (§5.5, D-E1-13): NFC; recusa de `title` vazio, com quebra de linha, caractere de controle ou
acima de 300 caracteres; `<>:"/\\|?*` e controles viram `_`; minúsculas (`str.lower()`); cada
espaço (categoria `Zs`) vira `-`; corte em 100 unidades UTF-16 sem partir um par substituto; nomes
reservados do Windows (`CON`, `NUL`, ...) não têm tratamento, porque com `.md` o sistema os aceita
(achado 7).
"""

import unicodedata

from llm_memory.storage.errors import StorageError

MAX_TITLE_LENGTH = 300
MAX_STEM_UTF16_UNITS = 100
EXTENSION = ".md"
FORBIDDEN_CHARACTERS = '<>:"/\\|?*'
REPLACEMENT = "_"
SPACE_REPLACEMENT = "-"
SPACE_CATEGORY = "Zs"
# Quebras de linha de `str.splitlines()`; as duas últimas não são caracteres de controle (Zl, Zp).
LINE_BREAKS = "\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"


def normalize_title(title: str) -> str:
    """Devolve o `title` em NFC ou recusa (`StorageError`) o que não pode virar `head`.

    *M1.3:* o comprimento (até 300) conta pontos de código depois da NFC. Além do que o PRD lista,
    recusa o substituto isolado (categoria `Cs`), que não tem forma em UTF-8 e quebraria a
    gravação do `.md`. As mensagens não repetem o texto do `title`.
    """
    normalized = unicodedata.normalize("NFC", title)
    if not normalized.strip():
        raise StorageError("title is empty or has only whitespace")
    if any(character in LINE_BREAKS for character in normalized):
        raise StorageError("title contains a line break")
    if any(unicodedata.category(character) == "Cc" for character in normalized):
        raise StorageError("title contains a control character")
    if any(unicodedata.category(character) == "Cs" for character in normalized):
        raise StorageError("title contains a lone surrogate")
    if len(normalized) > MAX_TITLE_LENGTH:
        raise StorageError(
            f"title has {len(normalized)} characters, more than the limit of {MAX_TITLE_LENGTH}"
        )
    return normalized


def replace_forbidden(text: str) -> str:
    """Troca cada caractere de `<>:"/\\|?*` e cada caractere de controle por `_` (achado 6).

    Os controles já são recusados em `normalize_title`; a troca fica como regra do nome.
    """
    return "".join(
        REPLACEMENT
        if character in FORBIDDEN_CHARACTERS or unicodedata.category(character) == "Cc"
        else character
        for character in text
    )


def replace_spaces(text: str) -> str:
    """Troca cada espaço (categoria Unicode `Zs`: espaço, NBSP, U+3000, ...) por `-` (D-E1-13)."""
    return "".join(
        SPACE_REPLACEMENT if unicodedata.category(character) == SPACE_CATEGORY else character
        for character in text
    )


def utf16_length(text: str) -> int:
    """Unidades UTF-16 do texto: o Windows conta assim; um caractere fora do plano básico pesa 2."""
    return sum(2 if ord(character) > 0xFFFF else 1 for character in text)


def cut_utf16(text: str, limit: int) -> str:
    """Corta o texto em no máximo `limit` unidades UTF-16, sem partir um par substituto."""
    units = 0
    for index, character in enumerate(text):
        units += utf16_length(character)
        if units > limit:
            return text[:index]
    return text


def stem(title: str) -> str:
    """Nome-base do arquivo (§5.5, D-E1-13): NFC, `_`, minúsculas, `-` no lugar do espaço, corte.

    A ordem importa: o `lower()` vem **antes** do corte porque pode mudar o comprimento (`İ` vira
    duas unidades); usa `str.lower()` e não `casefold()`, para não trocar letras (`ß`). Não apara
    espaço nem ponto do fim: com `.md` depois, `x-.md` e `x..md` funcionam (achados 6 e 7). *M1.3:*
    um corte que termine em `-` também fica como está. Dois `title` que só diferem na caixa, nos
    espaços ou em caracteres trocados dão o mesmo `stem`; a criação exclusiva (M1.4) cuida disso.
    """
    lowered = replace_forbidden(normalize_title(title)).lower()
    return cut_utf16(replace_spaces(lowered), MAX_STEM_UTF16_UNITS)


def file_name(title: str) -> str:
    """`<stem>.md`."""
    return stem(title) + EXTENSION


def file_name_with_id(title: str, memory_id: int) -> str:
    """`<stem> (<id>).md`: o nome usado quando `<stem>.md` já existe (criação exclusiva).

    O espaço antes do `(` não existe em nenhum `stem` (D-E1-13), então este nome nunca coincide
    com o nome natural de outro `title`: o `title` "a (57)" dá `a-(57).md`, e o sufixo do `title`
    "a" com `id` 57 dá `a (57).md`.
    """
    _require_id(memory_id)
    return f"{stem(title)} ({memory_id}){EXTENSION}"


def matches_title(name: str, title: str, memory_id: int) -> bool:
    """Diz se `name` é `<stem>.md` ou `<stem> (<id>).md` do `title` (para o `check` e o `recovery`).

    Comparação exata, com a caixa: o Windows guarda o nome como foi criado, e quem o criou usou
    `file_name` ou `file_name_with_id`. `title` inválido é `StorageError`, não `False`.
    """
    return name in (file_name(title), file_name_with_id(title, memory_id))


def _require_id(memory_id: int) -> None:
    if isinstance(memory_id, bool) or not isinstance(memory_id, int) or memory_id < 1:
        raise StorageError("memory id must be a positive integer")
