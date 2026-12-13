"""Armazenamento: SQLite, layout da pasta de dados, `head`s em disco e a fachada `Store`."""

from llm_memory.storage.db import (
    SCHEMA_VERSION,
    Database,
    Event,
    MemoryRow,
    PendingCreate,
    PendingExit,
    Trigger,
)
from llm_memory.storage.errors import StorageError
from llm_memory.storage.head_format import Head
from llm_memory.storage.heads import HeadEntry, HeadFile, HeadIndex, HeadStore
from llm_memory.storage.layout import Layout
from llm_memory.storage.recovery import RecoveryReport
from llm_memory.storage.store import Store

__all__ = [
    "SCHEMA_VERSION",
    "Database",
    "Event",
    "Head",
    "HeadEntry",
    "HeadFile",
    "HeadIndex",
    "HeadStore",
    "Layout",
    "MemoryRow",
    "PendingCreate",
    "PendingExit",
    "RecoveryReport",
    "StorageError",
    "Store",
    "Trigger",
]
