"""Layout da pasta de dados (PRD E1, §5.2): `home/memory.db` e `home/heads/`.

Os caminhos são só valores: construir um `Layout` não toca o disco. As pastas são criadas
**sob demanda**, por `create()`, quando um comando abre o armazenamento para gravar (D-E0-4);
quem só lê (`check`) nunca chama `create()`.
"""

from dataclasses import dataclass
from pathlib import Path

from llm_memory.storage.errors import StorageError

DB_NAME = "memory.db"
HEADS_DIR_NAME = "heads"


@dataclass(frozen=True)
class Layout:
    home: Path

    @property
    def db_path(self) -> Path:
        return self.home / DB_NAME

    @property
    def heads_dir(self) -> Path:
        return self.home / HEADS_DIR_NAME

    def create(self) -> None:
        """Cria `home` e `heads/` se faltarem; não altera o que já existe."""
        try:
            self.heads_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError(
                f"{self.heads_dir}: cannot create the data folders: {error.strerror or error}"
            ) from error
