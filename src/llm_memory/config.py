"""Configuração por variável de ambiente (PRD E0, §5.3).

Só `LLM_MEMORY_HOME` é lida. `ANTHROPIC_API_KEY` está reservada para a E2 e não é lida aqui.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

HOME_VAR = "LLM_MEMORY_HOME"
# Limite do caminho resolvido (PRD E1, §5.2, D-E1-4): o Windows sem `LongPathsEnabled` aceita
# 259 caracteres no caminho inteiro, e a pasta de dados ainda recebe `\heads\<nome>.md.tmp`.
MAX_HOME_LENGTH = 120

_ROOT_MARKER = "pyproject.toml"
_EXTENDED_PREFIX = "\\\\?\\"
_EXTENDED_UNC_PREFIX = "\\\\?\\UNC\\"


class ConfigError(Exception):
    """Configuração ausente ou inválida; a mensagem nomeia a variável."""


@dataclass(frozen=True)
class Config:
    home: Path


def find_repo_root(start: Path) -> Path:
    """Primeiro ancestral de `start` que contém `pyproject.toml`."""
    for folder in start.resolve().parents:
        if (folder / _ROOT_MARKER).is_file():
            return folder
    raise ConfigError(
        f"could not locate the repository root: no folder above {start} contains "
        f"{_ROOT_MARKER}, so it is not possible to check that {HOME_VAR} is outside it"
    )


def _plain(path: Path) -> str:
    """Texto do caminho já resolvido, sem o prefixo `\\\\?\\` (nem `\\\\?\\UNC\\`)."""
    text = str(path)
    if text.startswith(_EXTENDED_UNC_PREFIX):
        text = "\\\\" + text[len(_EXTENDED_UNC_PREFIX) :]
    elif text.startswith(_EXTENDED_PREFIX):
        text = text[len(_EXTENDED_PREFIX) :]
    return text


def _comparable(path: Path) -> str:
    """Forma textual para comparar caminhos já resolvidos: sem prefixo `\\\\?\\`, sem caixa."""
    return os.path.normcase(_plain(path))


def load(environ: Mapping[str, str] | None = None, repo_root: Path | None = None) -> Config:
    """Lê e valida a configuração.

    `environ` é `os.environ` quando `None`; `repo_root` é descoberta a partir deste arquivo
    quando `None`. Não cria nenhuma pasta (D-E0-4).
    """
    if environ is None:
        environ = os.environ
    if HOME_VAR not in environ:
        raise ConfigError(
            f"{HOME_VAR} is not set: provide the absolute path of the data folder, "
            "outside the repository"
        )
    value = environ[HOME_VAR]
    if not value.strip():
        raise ConfigError(
            f"{HOME_VAR} is empty: provide the absolute path of the data folder, "
            "outside the repository"
        )
    if not Path(value).is_absolute():
        raise ConfigError(f"{HOME_VAR} must be an absolute path, but got {value!r}")

    if repo_root is None:
        repo_root = find_repo_root(Path(__file__))
    home = Path(value).resolve()
    root = repo_root.resolve()
    home_key = _comparable(home)
    root_key = _comparable(root)
    if home_key == root_key:
        raise ConfigError(f"{HOME_VAR} must not be the repository root ({root}): {home}")
    if home_key.startswith(root_key.rstrip(os.sep) + os.sep):
        raise ConfigError(f"{HOME_VAR} must not be inside the repository ({root}): {home}")
    length = len(_plain(home))
    if length > MAX_HOME_LENGTH:
        raise ConfigError(
            f"{HOME_VAR} must have at most {MAX_HOME_LENGTH} characters after resolving, "
            f"but has {length}: {home}"
        )
    return Config(home=home)
