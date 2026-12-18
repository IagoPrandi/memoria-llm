"""Configuração por variável de ambiente (PRD E0, §5.3; PRD E2, §5.2).

`load` lê `LLM_MEMORY_HOME`, `LLM_MEMORY_EXTRACTION_MODEL` e (PRD E5a, §5.2)
`LLM_MEMORY_CONSOLIDATION_MODEL`; nunca toca em `ANTHROPIC_API_KEY`. `load_models` lê só os dois
modelos, para o `eval` (que não usa `LLM_MEMORY_HOME`). `load_answer_model` lê
`LLM_MEMORY_ANSWER_MODEL`, só para o `ask` (PRD E7, §5.3).
`load_api_key_from_dotenv` é chamada só pelo `ingest` (D-E2-3, variante) e nunca expõe o valor.
"""

import os
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass
from pathlib import Path

HOME_VAR = "LLM_MEMORY_HOME"
MODEL_VAR = "LLM_MEMORY_EXTRACTION_MODEL"
DEFAULT_EXTRACTION_MODEL = "claude-haiku-5-5"
CONSOLIDATION_MODEL_VAR = "LLM_MEMORY_CONSOLIDATION_MODEL"
DEFAULT_CONSOLIDATION_MODEL = "claude-haiku-5-5"  # D18 alterada em 18/12/2026 (E11, §2.4)
ANSWER_MODEL_VAR = "LLM_MEMORY_ANSWER_MODEL"
DEFAULT_ANSWER_MODEL = "claude-sonnet-5-5"
API_KEY_VAR = "ANTHROPIC_API_KEY"
OPENROUTER_KEY_VAR = "OPENROUTER_API_KEY"  # só da condição `rag` do `eval` (PRD E11, §5.3)
_ROOT_MARKER = "pyproject.toml"
_EXTENDED_PREFIX = "\\\\?\\"
_EXTENDED_UNC_PREFIX = "\\\\?\\UNC\\"


class ConfigError(Exception):
    """Configuração ausente ou inválida; a mensagem nomeia a variável."""


@dataclass(frozen=True)
class Config:
    home: Path
    extraction_model: str = DEFAULT_EXTRACTION_MODEL
    consolidation_model: str = DEFAULT_CONSOLIDATION_MODEL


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
    if _is_below(home_key, root_key):
        raise ConfigError(f"{HOME_VAR} must not be inside the repository ({root}): {home}")
    extraction_model, consolidation_model = load_models(environ)
    return Config(
        home=home, extraction_model=extraction_model, consolidation_model=consolidation_model
    )


def _is_below(path_key: str, root_key: str) -> bool:
    return path_key.startswith(root_key.rstrip(os.sep) + os.sep)


def within_repository(path: Path, repo_root: Path) -> bool:
    """`True` se `path` é a raiz do repositório ou está dentro dela (mesma regra do `load`)."""
    path_key = _comparable(path.resolve())
    root_key = _comparable(repo_root.resolve())
    return path_key == root_key or _is_below(path_key, root_key)


def load_models(environ: Mapping[str, str] | None = None) -> tuple[str, str]:
    """`(modelo de extração, modelo de consolidação)`; sem `LLM_MEMORY_HOME` (PRD E5a, §5.2)."""
    if environ is None:
        environ = os.environ
    return (
        _model(environ, MODEL_VAR, DEFAULT_EXTRACTION_MODEL),
        _model(environ, CONSOLIDATION_MODEL_VAR, DEFAULT_CONSOLIDATION_MODEL),
    )


def load_answer_model(environ: Mapping[str, str] | None = None) -> str:
    """Modelo que responde no `ask` (`LLM_MEMORY_ANSWER_MODEL`); o `eval` usa `--answer-model`."""
    if environ is None:
        environ = os.environ
    return _model(environ, ANSWER_MODEL_VAR, DEFAULT_ANSWER_MODEL)


def _model(environ: Mapping[str, str], variable: str, default: str) -> str:
    if variable not in environ:
        return default
    value = environ[variable]
    if not value or any(character.isspace() for character in value):
        raise ConfigError(f"{variable} must be a non-empty model name without whitespace")
    return value


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def load_api_key_from_dotenv(
    repo_root: Path, environ: MutableMapping[str, str], variable: str = API_KEY_VAR
) -> bool:
    """Copia `variable` (padrão `ANTHROPIC_API_KEY`; a `rag` do `eval` pede também a
    `OPENROUTER_API_KEY`) de `<repo_root>/.env` para `environ` se a variável falta.

    A variável definida vence o arquivo. Arquivo ausente, ou sem a linha (ou com valor vazio), não
    é erro: devolve `False`. Aceita linhas `CHAVE=valor`, ignora vazias e `#`, e tira um par de
    aspas simples ou duplas em volta do valor. Só essa variável é copiada; o valor nunca aparece em
    mensagem. Arquivo ilegível ou que não é UTF-8 é `ConfigError`, sem o conteúdo.
    """
    if variable in environ:
        return False
    path = repo_root / ".env"
    try:
        content = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return False
    except OSError as error:
        raise ConfigError(f"could not read {path}: {error.strerror}") from error
    except UnicodeDecodeError as error:
        raise ConfigError(f"{path} is not valid UTF-8") from error
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, value = line.partition("=")
        if separator and name.strip() == variable:
            value = _unquote(value.strip())
            if value:
                environ[variable] = value
                return True
    return False
