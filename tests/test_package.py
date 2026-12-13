import importlib
from importlib.metadata import version

import llm_memory

SUBPACKAGES = ("storage", "ingestion", "consolidation", "read")


def test_package_imports_all_subpackages():
    for name in SUBPACKAGES:
        module = importlib.import_module(f"llm_memory.{name}")
        assert module.__name__ == f"llm_memory.{name}"
        assert module.__file__ is not None, f"llm_memory.{name} sem __init__.py"


def test_version_matches_pyproject():
    assert llm_memory.__version__ == version("llm-memory")
