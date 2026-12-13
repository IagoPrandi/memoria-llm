"""`head`s em disco e índice em memória (PRD E1, §5.7; RF-16, RF-20; D-E1-6, D-E1-7, D-E1-9).

Cada `head` é um `.md` em `heads/`. O SQLite é a verdade (princípio 1): o `.md` é **gerado** dos
`trigger`s gravados, nunca dos argumentos do chamador. Três regras valem para todo arquivo:

- nada se sobrescreve em silêncio: arquivo novo só por `os.link` (falha se o nome existe, mesmo
  com outra caixa, achados 8 e 18); troca só por `os.replace` de um `.md.tmp` já gravado com
  `flush` e `fsync` (achados 12 e 13);
- todo *handle* é fechado (`with`) antes de trocar ou apagar: o Windows recusa os dois com o
  arquivo aberto (achado 12);
- nada se repete e nada se esconde (D-E1-7): o `PermissionError` de um leitor concorrente sobe
  como `StorageError` e o `recovery` (M1.5) retoma na próxima abertura.

`HeadIndex` (D-E1-6) guarda `id -> HeadEntry` e `title -> [ids]` em memória: é montado por uma
varredura na primeira vez que é usado e mantido pelas operações de `HeadStore` no mesmo processo
(processo único, D15); nada novo no disco.
"""

import os
from bisect import insort
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from llm_memory.storage.db import Database, Hook, PendingCreate, Trigger
from llm_memory.storage.errors import StorageError
from llm_memory.storage.filenames import (
    EXTENSION,
    file_name,
    file_name_with_id,
    normalize_title,
)
from llm_memory.storage.head_format import Head, parse_bytes, render, render_body

TEMP_SUFFIX = ".tmp"


@dataclass(frozen=True)
class HeadEntry:
    """Linha do índice: o que a E2 e a E4 (e a M1.5, para os nomes) precisam de cada `head`."""

    id: int
    title: str
    name: str
    previous: int | None
    events: tuple[int, ...]
    consolidated: bool


@dataclass(frozen=True)
class HeadFile:
    """Um `.md` lido da pasta: o nome, o `Head` (análise estrita) e o corpo, sem interpretá-lo."""

    name: str
    head: Head
    body: str


class HeadIndex:
    """`id -> HeadEntry` e `title -> [ids]` (pelo `title` exato, em NFC; a caixa conta)."""

    def __init__(self, entries: Iterable[HeadEntry] = ()):
        self._by_id: dict[int, HeadEntry] = {}
        self._by_title: dict[str, list[int]] = {}
        for entry in entries:
            self.add(entry)

    def add(self, entry: HeadEntry) -> None:
        """Entra um `head`; dois `.md` com o mesmo `id` são `StorageError` (o `check` os lista)."""
        known = self._by_id.get(entry.id)
        if known is not None:
            raise StorageError(f"head id {entry.id} is in two files: {known.name} and {entry.name}")
        self._by_id[entry.id] = entry
        insort(self._by_title.setdefault(entry.title, []), entry.id)

    def remove(self, memory_id: int) -> None:
        entry = self._by_id.pop(memory_id, None)
        if entry is None:
            raise StorageError(f"head id {memory_id} is not in the index")
        self._by_title[entry.title].remove(memory_id)

    def replace(self, entry: HeadEntry) -> None:
        """Troca a linha de um `head` que já está no índice."""
        self.remove(entry.id)
        self.add(entry)

    def get(self, memory_id: int) -> HeadEntry | None:
        return self._by_id.get(memory_id)

    def ids_for_title(self, title: str) -> list[int]:
        """`id`s dos `head`s com exatamente este `title` (NFC), em ordem crescente."""
        return list(self._by_title.get(normalize_title(title), ()))

    def __contains__(self, memory_id: object) -> bool:
        return memory_id in self._by_id

    def __len__(self) -> int:
        return len(self._by_id)

    def __iter__(self) -> Iterator[HeadEntry]:
        return iter(self._by_id.values())


@contextmanager
def _file_errors(path: Path, action: str) -> Iterator[None]:
    """Converte `OSError` em `StorageError` com o caminho e a ação, sem nova tentativa."""
    try:
        yield
    except OSError as error:
        raise StorageError(f"{path}: cannot {action}: {error.strerror or error}") from error


def _call(hook: Hook | None, name: str) -> None:
    if hook is not None:
        hook(name)


def _read(path: Path) -> bytes:
    with _file_errors(path, "read the file"):
        return path.read_bytes()  # abre, lê e fecha: nenhum handle sobra


def _write_temp(path: Path, data: bytes) -> None:
    """Grava o `.md.tmp` em binário (sem tradução de fim de linha), com `flush` e `fsync`.

    Um `.md.tmp` antigo (queda anterior) é lixo sem dono: é truncado, nunca é um `head`.
    """
    with _file_errors(path, "write the temporary file"), open(path, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def _link(source: Path, target: Path) -> bool:
    """Publica por `os.link`; `False` se o nome já existe (inclusive com outra caixa)."""
    try:
        os.link(source, target)
    except FileExistsError:
        return False
    except OSError as error:
        raise StorageError(
            f"{target}: cannot publish the file: {error.strerror or error}"
        ) from error
    return True


def scan_directory(heads_dir: Path) -> list[HeadFile]:
    """Lê todos os `.md` da pasta (análise estrita), em ordem de `id`; ignora `.md.tmp`.

    *M1.4:* só nomes que terminam em `.md` são `head`s; qualquer outro arquivo (`.md.tmp`,
    `Thumbs.db`, ...) é ignorado. `.md` malformado, ilegível ou pasta ausente é `StorageError`.
    Dois `.md` com o mesmo `id` **não** são recusados aqui (o `check` os lista); o `HeadIndex` os
    recusa.
    """
    with _file_errors(heads_dir, "list the heads folder"), os.scandir(heads_dir) as entries:
        names = sorted(entry.name for entry in entries if entry.name.endswith(EXTENSION))
    files = []
    for name in names:
        head, body = parse_bytes(_read(heads_dir / name), name)
        files.append(HeadFile(name, head, body))
    return sorted(files, key=lambda file: (file.head.id, file.name))


def _entry(name: str, head: Head) -> HeadEntry:
    return HeadEntry(head.id, head.title, name, head.previous, head.events, head.consolidated)


class HeadStore:
    """Operações de `head` sobre `heads/` e o SQLite (§5.7); a fachada pública é `Store`."""

    def __init__(self, db: Database, heads_dir: Path):
        if not db.writable:
            raise StorageError(f"{db.path}: head operations need a database opened to write")
        self.db = db
        self.heads_dir = heads_dir
        self._index: HeadIndex | None = None

    @property
    def index(self) -> HeadIndex:
        """O índice; montado por uma varredura na primeira vez que é pedido (D-E1-6)."""
        if self._index is None:
            self._index = HeadIndex(_entry(file.name, file.head) for file in self.scan_heads())
        return self._index

    def scan_heads(self) -> list[HeadFile]:
        """Varre a pasta (sempre lê o disco; não usa nem altera o índice)."""
        return scan_directory(self.heads_dir)

    def read_head(self, memory_id: int) -> Head:
        """Lê o `.md` de um `head` (análise estrita); `id` ausente é `StorageError`."""
        entry = self._require(memory_id)
        head, _ = parse_bytes(_read(self.heads_dir / entry.name), entry.name)
        if head.id != memory_id:
            raise StorageError(
                f"{entry.name}: the file has head id {head.id}, expected {memory_id}"
            )
        return head

    def create_head(
        self,
        title: str,
        *,
        triggers: Sequence[Trigger],
        collides_with: int | None = None,
        hook: Hook | None = None,
    ) -> int:
        """Cria um `head` em três passos (D-E1-9) e devolve o `id`.

        Antes de qualquer gravação: normaliza o `title` (NFC), recusa `triggers` vazio (D-E1-12,
        RF-03) e gera o corpo, que recusa `excerpt` com `\\r` (M1.3): uma recusa depois do passo 1
        deixaria um `pending_creates` que o `recovery` não refaz.

        1. uma transação aloca o `id`, grava os `trigger`s e a linha de `pending_creates`;
        2. gera o `.md` **do SQLite** (`consolidated: false`, sem `previous`), grava
           `<nome>.md.tmp` e o publica por `os.link` em `<stem>.md` ou, se o nome existe (outra
           caixa, `stem` cortado igual), em `<stem> (<id>).md`; se este também existe,
           `StorageError`; apaga o `.tmp`;
        3. apaga a linha de `pending_creates`.

        Pontos de `hook` (§5.8): `before_commit`, `after_step_1`, `after_tmp`, `after_link`,
        `after_step_2`, `after_step_3`.
        """
        title = normalize_title(title)
        if not triggers:
            raise StorageError("a head needs at least one trigger")
        render_body(triggers)
        memory_id = self.db.create_memory_record(title, triggers, collides_with, hook)
        _call(hook, "after_step_1")
        self._publish(memory_id, title, collides_with, hook)
        _call(hook, "after_step_2")
        self.db.delete_pending_create(memory_id)
        _call(hook, "after_step_3")
        return memory_id

    def replace_head(self, head: Head, *, hook: Hook | None = None) -> None:
        """Troca o conteúdo do `.md` de `head.id`: mesmo arquivo, mesmo nome.

        O `title` e o `id` não mudam (o `rename` é da E3). O texto é regerado do SQLite: os
        `events` de `head` têm de coincidir com os `trigger`s dele. Grava `<nome>.md.tmp` com
        `flush` e `fsync`, chama `hook("after_tmp")` e troca por `os.replace`; arquivo aberto por
        outro leitor é `StorageError`, sem nova tentativa (D-E1-7, achado 12). Uma falha antes do
        `os.replace` deixa o arquivo antigo intacto (e, se foi depois do `.tmp`, o `.tmp`, que o
        `recovery` apaga).
        """
        entry = self._require(head.id)
        if head.title != entry.title:
            raise StorageError(f"head {head.id}: the title cannot change here (rename is E3)")
        self.replace_file(entry.name, head, hook=hook)

    def replace_file(self, name: str, head: Head, *, hook: Hook | None = None) -> None:
        """Troca o conteúdo do `.md` de nome `name`, sem consultar o índice (M1.5).

        Existe para a saída da `surface` e o `recovery`, que sabem o nome do arquivo e **não
        varrem** (§5.8): quem chama já leu o arquivo e derivou `head` dele (`id` e `title` não
        mudam). Mesma regra de `replace_head`: `.md.tmp` com `flush` e `fsync`, `hook("after_tmp")`,
        `os.replace`, sem nova tentativa. O índice, se já estiver montado, acompanha a troca; se
        não, nada é montado (a primeira consulta lerá o disco já trocado).
        """
        data = render(head, self.db.triggers_of(head.id)).encode("utf-8")
        target = self.heads_dir / name
        if not target.is_file():
            raise StorageError(f"{target}: the file to replace does not exist")
        temp = self.heads_dir / (name + TEMP_SUFFIX)
        _write_temp(temp, data)
        _call(hook, "after_tmp")
        with _file_errors(target, "replace the file (it may be open elsewhere; no retry)"):
            os.replace(temp, target)
        if self._index is not None:
            self._index.replace(_entry(name, head))

    def delete_head(self, memory_id: int) -> None:
        """Apaga o `.md` de um `head`; `id` ou arquivo ausente é `StorageError`."""
        entry = self._require(memory_id)
        self.delete_file(entry.name, memory_id)

    def delete_file(self, name: str, memory_id: int) -> None:
        """Apaga o `.md` de nome `name`, sem consultar o índice (M1.5); ausente é `StorageError`.

        `memory_id` é o `id` que o arquivo tem: se o índice já está montado e guarda esse `id` com
        este nome, a linha sai dele. Quem chama já leu o arquivo (o `recovery` só apaga o que tem
        o `id` esperado).
        """
        path = self.heads_dir / name
        with _file_errors(path, "delete the file (it may be open elsewhere; no retry)"):
            os.unlink(path)
        if self._index is not None:
            entry = self._index.get(memory_id)
            if entry is not None and entry.name == name:
                self._index.remove(memory_id)

    def read_file(self, name: str) -> HeadFile | None:
        """Lê o `.md` de nome `name`, sem índice e sem varredura (o `recovery` não varre, §5.8).

        Arquivo ausente é `None`; malformado ou ilegível é `StorageError`.
        """
        path = self.heads_dir / name
        if not path.is_file():
            return None
        head, body = parse_bytes(_read(path), name)
        return HeadFile(name, head, body)

    def published_name(self, memory_id: int, title: str) -> str | None:
        """Nome do `.md` de `memory_id` entre `<stem>.md` e `<stem> (<id>).md`; `None` se nenhum.

        Lê no máximo dois arquivos, pelo nome (o `title` é o do `pending_creates`, em NFC); um
        arquivo com esse nome mas com outro `id` é de outro `head` e não conta.
        """
        for name in (file_name(title), file_name_with_id(title, memory_id)):
            file = self.read_file(name)
            if file is not None and file.head.id == memory_id:
                return name
        return None

    def finish_create(self, pending: PendingCreate, *, hook: Hook | None = None) -> bool:
        """Refaz o passo 2 de `create_head` para uma linha de `pending_creates` (o `recovery`).

        Se o `.md` já foi publicado com o `id` (qualquer um dos dois nomes), não faz nada e
        devolve `False`; senão gera o `head` do SQLite e o publica como `create_head` (por
        `os.link`, com o sufixo ` (<id>)` se o nome natural é de outro `head`) e devolve `True`.
        """
        if self.published_name(pending.memory_id, pending.title) is not None:
            return False
        self._publish(pending.memory_id, pending.title, pending.collides_with, hook)
        return True

    def remove_temp_files(self) -> int:
        """Apaga os `.md.tmp` de `heads/` (lixo de uma queda) e devolve quantos eram."""
        with (
            _file_errors(self.heads_dir, "list the heads folder"),
            os.scandir(self.heads_dir) as entries,
        ):
            names = sorted(e.name for e in entries if e.name.endswith(EXTENSION + TEMP_SUFFIX))
        for name in names:
            path = self.heads_dir / name
            with _file_errors(path, "delete the temporary file"):
                os.unlink(path)
        return len(names)

    def _require(self, memory_id: int) -> HeadEntry:
        entry = self.index.get(memory_id)
        if entry is None:
            raise StorageError(f"{self.heads_dir}: there is no head with id {memory_id}")
        return entry

    def _publish(
        self, memory_id: int, title: str, collides_with: int | None, hook: Hook | None
    ) -> None:
        """Passo 2 de `create_head`: gera, grava o `.tmp`, publica por `os.link`, apaga o `.tmp`."""
        triggers = self.db.triggers_of(memory_id)
        head = Head(
            memory_id,
            title,
            None,
            None,
            collides_with,
            tuple(trigger.event_id for trigger in triggers),
            False,
        )
        data = render(head, triggers).encode("utf-8")
        name = file_name(title)
        temp = self.heads_dir / (name + TEMP_SUFFIX)
        _write_temp(temp, data)
        _call(hook, "after_tmp")
        if not _link(temp, self.heads_dir / name):
            name = file_name_with_id(title, memory_id)
            if not _link(temp, self.heads_dir / name):
                raise StorageError(f"{self.heads_dir / name}: the file already exists")
        if self._index is not None:  # índice montado: acompanha o disco
            self._index.add(_entry(name, head))
        _call(hook, "after_link")
        with _file_errors(temp, "delete the temporary file"):
            os.unlink(temp)
