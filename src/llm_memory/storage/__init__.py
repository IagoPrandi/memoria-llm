"""Armazenamento: SQLite, layout da pasta de dados, a fachada `Store` e `check`.

`check` fica em `llm_memory.storage.check` (a função não é reexportada aqui: o nome esconderia o
módulo); `Problem` é o resultado dele.
"""

from llm_memory.storage.check import Problem
from llm_memory.storage.db import (
    SCHEMA_VERSION,
    Database,
    Decision,
    Event,
    HeadRow,
    MemoryRow,
    Trigger,
)
from llm_memory.storage.errors import StorageError
from llm_memory.storage.layout import Layout
from llm_memory.storage.store import Store

__all__ = [
    "SCHEMA_VERSION",
    "Database",
    "Decision",
    "Event",
    "HeadRow",
    "Layout",
    "MemoryRow",
    "Problem",
    "StorageError",
    "Store",
    "Trigger",
]
