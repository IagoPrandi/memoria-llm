"""Formato do `head` `.md` (PRD E1, §5.6; RF-16; D-E1-5): `Head`, `render` e `parse` estrito.

O arquivo é um frontmatter de linhas fixas entre duas linhas `---`, seguido do corpo:

    ---
    id: 87
    title: Ana lives in Santos.
    previous: 42
    linked_by: ingestion
    collides_with: 55
    events: [31, 58]
    consolidated: true
    ---
    ## Event 31
    - um item por trecho (`excerpt`)

O SQLite é a verdade (princípio 1): o corpo é **gerado** dos `trigger`s (`render_body`) e o
`parse` **não o interpreta**; o `check` (M1.6) o compara com a regeração. A análise é própria,
sem biblioteca de YAML (RNF-01), e estrita: tudo o que foge do formato é `StorageError` com o
nome do arquivo. O texto é UTF-8 sem BOM, com `\\n`; quem grava usa `render(...).encode("utf-8")`
em modo binário (sem tradução de fim de linha) e quem lê usa `parse_bytes`.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from llm_memory.storage.db import Trigger
from llm_memory.storage.errors import StorageError
from llm_memory.storage.filenames import normalize_title

LINKED_BY_VALUES = ("ingestion", "read", "periodic")
FENCE = "---"
# Ordem fixa das linhas do frontmatter.
FIELD_ORDER = ("id", "title", "previous", "linked_by", "collides_with", "events", "consolidated")
REQUIRED_FIELDS = ("id", "title", "events", "consolidated")

_NUMBER = re.compile(r"[1-9][0-9]*")
_EVENTS = re.compile(r"\[([1-9][0-9]*(?:, [1-9][0-9]*)*)\]")
_BOOLEANS = {"true": True, "false": False}


@dataclass(frozen=True)
class Head:
    """Campos do frontmatter de um `head`. Imutável; valida os campos ao ser criado.

    `previous` e `linked_by` andam juntos (como no esquema); `events` é a tupla dos `id`s dos
    `event`s em ordem estritamente crescente e **nunca vazia**: todo `head` nasce com ao menos um
    `trigger` (RF-03, D-E1-12). `title` já vem em NFC (use `normalize_title`).
    """

    id: int
    title: str
    previous: int | None
    linked_by: str | None
    collides_with: int | None
    events: tuple[int, ...]
    consolidated: bool

    def __post_init__(self) -> None:
        _require_number("id", self.id)
        if normalize_title(self.title) != self.title:
            raise StorageError("title is not in NFC form")
        if (self.previous is None) != (self.linked_by is None):
            raise StorageError("previous and linked_by must be both set or both unset")
        if self.previous is not None:
            _require_number("previous", self.previous)
        if self.linked_by is not None and self.linked_by not in LINKED_BY_VALUES:
            raise StorageError(f"linked_by must be one of {', '.join(LINKED_BY_VALUES)}")
        if self.collides_with is not None:
            _require_number("collides_with", self.collides_with)
        if not isinstance(self.events, tuple) or not self.events:
            raise StorageError("events must be a non-empty tuple")
        for event_id in self.events:
            _require_number("events", event_id)
        if any(later <= earlier for earlier, later in pairwise(self.events)):
            raise StorageError("events must be in strictly ascending order")
        if not isinstance(self.consolidated, bool):
            raise StorageError("consolidated must be true or false")


def render(head: Head, triggers: Sequence[Trigger]) -> str:
    """Texto completo do `.md`: frontmatter de `head` mais o corpo gerado de `triggers`.

    Os `event_id`s de `triggers` (na ordem recebida, a de `Database.triggers_of`) têm de ser
    exatamente `head.events`; divergência é erro do chamador (`StorageError`), não ajuste.
    """
    event_ids = tuple(trigger.event_id for trigger in triggers)
    if event_ids != head.events:
        raise StorageError(
            f"head {head.id}: events {list(head.events)} do not match "
            f"the trigger event ids {list(event_ids)}"
        )
    return _render_header(head) + render_body(triggers)


def render_body(triggers: Sequence[Trigger]) -> str:
    """Corpo do `head`: `## Event <id>` e um `- ` por `excerpt`, gerado só dos `trigger`s.

    Uma quebra de linha dentro de um `excerpt` vira continuação recuada com 2 espaços. O mesmo
    texto sai para os mesmos `trigger`s (o `check` compara o corpo do arquivo com esta saída).
    O texto de um `excerpt` não pode ter `\\r` nem substituto isolado (não cabem no formato):
    *M1.3:* é `StorageError`, e o chamador deve gerar o corpo **antes** de abrir a transação
    de `create_head`, para a falha não deixar um `pending_creates` que o `recovery` não refaz.
    """
    lines: list[str] = []
    for trigger in triggers:
        lines.append(f"## Event {trigger.event_id}")
        for excerpt in trigger.excerpts:
            _require_excerpt(trigger.event_id, excerpt)
            first, *continuation = excerpt.split("\n")
            lines.append(f"- {first}")
            lines.extend(f"  {line}" for line in continuation)
    return "".join(f"{line}\n" for line in lines)


def parse(text: str, name: str) -> tuple[Head, str]:
    """Lê o `.md` e devolve o `Head` e o corpo (sem interpretá-lo); `name` vai nos erros.

    Estrito: `title` é tudo o que vem depois de `title: ` até o fim da linha; linha desconhecida
    ou malformada, campo repetido, ordem trocada, `\\r`, falta de `\\n` final, campo obrigatório
    ausente ou valor malformado é `StorageError` com o nome do arquivo.
    """
    try:
        return _parse(text)
    except StorageError as error:
        raise StorageError(f"{name}: {error}") from error


def parse_bytes(data: bytes, name: str) -> tuple[Head, str]:
    """Como `parse`, a partir dos bytes do arquivo: UTF-8 estrito (o `parse` recusa um BOM)."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise StorageError(f"{name}: file is not valid UTF-8") from error
    return parse(text, name)


def _render_header(head: Head) -> str:
    lines = [FENCE, f"id: {head.id}", f"title: {head.title}"]
    if head.previous is not None:
        lines.append(f"previous: {head.previous}")
        lines.append(f"linked_by: {head.linked_by}")
    if head.collides_with is not None:
        lines.append(f"collides_with: {head.collides_with}")
    lines.append(f"events: [{', '.join(str(event_id) for event_id in head.events)}]")
    lines.append(f"consolidated: {'true' if head.consolidated else 'false'}")
    lines.append(FENCE)
    return "".join(f"{line}\n" for line in lines)


def _parse(text: str) -> tuple[Head, str]:
    if "\r" in text:
        raise StorageError("carriage return found: line endings must be \\n")
    if not text.endswith("\n"):
        raise StorageError("the file must end with a newline")
    lines = text.split("\n")
    if lines[0] != FENCE:
        raise StorageError(f"the first line must be '{FENCE}' (UTF-8 without BOM)")
    values: dict[str, str] = {}
    last_position = -1
    for index, line in enumerate(lines[1:-1], start=1):
        if line == FENCE:
            body = "\n".join(lines[index + 1 :])
            break
        key, separator, value = line.partition(": ")
        if not separator or key not in FIELD_ORDER:
            raise StorageError(f"line {index + 1} is not a known field written as 'name: value'")
        if key in values:
            raise StorageError(f"line {index + 1}: field '{key}' is repeated")
        position = FIELD_ORDER.index(key)
        if position < last_position:
            raise StorageError(f"line {index + 1}: field '{key}' is out of order")
        values[key] = value
        last_position = position
    else:
        raise StorageError(f"the closing '{FENCE}' line is missing")
    for field in REQUIRED_FIELDS:
        if field not in values:
            raise StorageError(f"required field '{field}' is missing")
    head = Head(
        id=_to_number("id", values["id"]),
        title=values["title"],
        previous=_to_number("previous", values["previous"]) if "previous" in values else None,
        linked_by=values.get("linked_by"),
        collides_with=(
            _to_number("collides_with", values["collides_with"])
            if "collides_with" in values
            else None
        ),
        events=_to_events(values["events"]),
        consolidated=_to_boolean(values["consolidated"]),
    )
    return head, body


def _to_number(field: str, value: str) -> int:
    if _NUMBER.fullmatch(value) is None:
        raise StorageError(f"field '{field}' must be a positive integer without leading zeros")
    return int(value)


def _to_events(value: str) -> tuple[int, ...]:
    match = _EVENTS.fullmatch(value)
    if match is None:
        raise StorageError("field 'events' must look like '[31, 58]' (positive integers)")
    return tuple(int(number) for number in match.group(1).split(", "))


def _to_boolean(value: str) -> bool:
    if value not in _BOOLEANS:
        raise StorageError("field 'consolidated' must be true or false")
    return _BOOLEANS[value]


def _require_number(field: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise StorageError(f"{field} must be a positive integer")


def _require_excerpt(event_id: int, excerpt: str) -> None:
    if not isinstance(excerpt, str):
        raise StorageError(f"event {event_id}: an excerpt must be text")
    if "\r" in excerpt:
        raise StorageError(f"event {event_id}: an excerpt contains a carriage return")
    try:
        excerpt.encode("utf-8")
    except UnicodeEncodeError as error:
        raise StorageError(f"event {event_id}: an excerpt contains a lone surrogate") from error
