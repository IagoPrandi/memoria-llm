"""Layout da pasta de dados (PRD E1, §5.0): só `home/memory.db`.

Os caminhos são só valores: construir um `Layout` não toca o disco. A pasta é criada **sob
demanda**, por `create()`, quando um comando abre o armazenamento para gravar (D-E0-4); quem só lê
(`check`) nunca chama `create()`.
"""

from dataclasses import dataclass
from pathlib import Path

from llm_memory.storage.errors import StorageError

DB_NAME = "memory.db"


@dataclass(frozen=True)
class Layout:
    home: Path

    @property
    def db_path(self) -> Path:
        return self.home / DB_NAME

    def create(self) -> None:
        """Cria `home` se faltar; não altera o que já existe."""
        try:
            self.home.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError(
                f"{self.home}: cannot create the data folder: {error.strerror or error}"
            ) from error
