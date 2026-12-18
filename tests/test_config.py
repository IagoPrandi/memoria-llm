import dataclasses
import os
from collections.abc import Iterator, Mapping
from pathlib import Path

import pytest

from llm_memory import config
from llm_memory.config import (
    ConfigError,
    load,
    load_answer_model,
    load_models,
    within_repository,
)

HOME_VAR = "LLM_MEMORY_HOME"
REAL_REPO_ROOT = Path(__file__).resolve().parents[1]

windows_only = pytest.mark.skipif(os.name != "nt", reason="regra de caminhos do Windows")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Raiz de repositório de teste: nada é criado em disco."""
    return tmp_path / "repo"


def test_load_accepts_valid_home_outside_repo(tmp_path, repo):
    home = tmp_path / "dados"

    result = load({HOME_VAR: str(home)}, repo_root=repo)

    assert result.home == home.resolve()
    assert isinstance(result.home, Path)


def test_load_does_not_create_home_folder(tmp_path, repo):
    home = tmp_path / "dados" / "memoria"

    load({HOME_VAR: str(home)}, repo_root=repo)

    assert not home.exists()
    assert not home.parent.exists()


def test_load_returns_immutable_config(tmp_path, repo):
    result = load({HOME_VAR: str(tmp_path / "dados")}, repo_root=repo)

    with pytest.raises(dataclasses.FrozenInstanceError):
        result.home = tmp_path


def test_load_reads_process_environment_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv(HOME_VAR, str(tmp_path / "dados"))

    result = load()

    assert result.home == (tmp_path / "dados").resolve()


def test_load_rejects_missing_variable(repo):
    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({}, repo_root=repo)

    assert "is not set" in str(error.value)


def test_load_rejects_missing_variable_in_process_environment(monkeypatch):
    monkeypatch.delenv(HOME_VAR, raising=False)

    with pytest.raises(ConfigError, match=HOME_VAR):
        load()


@pytest.mark.parametrize("value", ["", " ", "   \t "])
def test_load_rejects_empty_or_blank_variable(repo, value):
    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: value}, repo_root=repo)

    assert "is empty" in str(error.value)


@pytest.mark.parametrize("value", ["dados", "dados/memoria", "..", "./dados"])
def test_load_rejects_relative_home(tmp_path, monkeypatch, repo, value):
    # Sem a regra, o caminho relativo seria resolvido contra esta pasta, fora do repositório.
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: value}, repo_root=repo)

    assert "absolute path" in str(error.value)


@windows_only
@pytest.mark.parametrize("value", ["\\dados", "C:dados"])
def test_load_rejects_windows_rooted_or_drive_relative_home(repo, value):
    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: value}, repo_root=repo)

    assert "absolute path" in str(error.value)


def test_load_rejects_home_equal_to_repo_root(repo):
    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: str(repo)}, repo_root=repo)

    assert "repository root" in str(error.value)


def test_load_rejects_home_equal_to_repo_root_after_resolving_dotdot(repo):
    value = str(repo / "dados" / "..")

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: value}, repo_root=repo)

    assert "repository root" in str(error.value)


def test_load_rejects_home_inside_repo(repo):
    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: str(repo / "dados")}, repo_root=repo)

    assert "inside the repository" in str(error.value)


def test_load_rejects_home_deeply_inside_repo(repo):
    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: str(repo / "a" / "b" / "c")}, repo_root=repo)

    assert "inside the repository" in str(error.value)


def test_load_rejects_home_inside_repo_after_resolving_dotdot(repo):
    value = str(repo / "a" / ".." / "dados")

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: value}, repo_root=repo)

    assert "inside the repository" in str(error.value)


@windows_only
def test_load_rejects_home_inside_repo_case_insensitive(tmp_path):
    # Pastas inexistentes: o resolve() não corrige a caixa, só a comparação pode igualá-las.
    repo = tmp_path / "Repo"
    value = str(tmp_path / "REPO" / "Dados")

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: value}, repo_root=repo)

    assert "inside the repository" in str(error.value)


@windows_only
def test_load_rejects_home_equal_to_repo_root_case_insensitive(tmp_path):
    repo = tmp_path / "Repo"
    value = str(tmp_path / "rEPO")

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: value}, repo_root=repo)

    assert "repository root" in str(error.value)


@windows_only
def test_load_rejects_home_inside_repo_with_extended_length_prefix(tmp_path):
    repo = tmp_path / "repo"
    value = "\\\\?\\" + str(tmp_path / "repo" / "dados")

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: value}, repo_root=repo)

    assert "inside the repository" in str(error.value)


@windows_only
def test_load_accepts_home_with_extended_length_prefix_outside_repo(tmp_path, repo):
    value = "\\\\?\\" + str(tmp_path / "dados")

    result = load({HOME_VAR: value}, repo_root=repo)

    assert result.home.name == "dados"


@windows_only
def test_comparable_strips_extended_length_prefixes_and_ignores_case():
    assert config._comparable(Path("\\\\?\\C:\\Dados\\X")) == "c:\\dados\\x"
    assert config._comparable(Path("\\\\?\\UNC\\Srv\\Share\\X")) == "\\\\srv\\share\\x"
    assert config._comparable(Path("C:\\Dados\\X")) == "c:\\dados\\x"


def test_load_accepts_a_long_home(tmp_path, repo):
    # D-E1-19: o limite de 120 caracteres saiu; um caminho longo é aceito como qualquer outro.
    home = tmp_path.resolve() / ("d" * 200)

    result = load({HOME_VAR: str(home)}, repo_root=repo)

    assert result.home == home
    assert not home.exists()
    assert not hasattr(config, "MAX_HOME_LENGTH")


@windows_only
def test_plain_strips_extended_length_prefixes_but_keeps_case():
    assert config._plain(Path("\\\\?\\C:\\Dados\\X")) == "C:\\Dados\\X"
    assert config._plain(Path("\\\\?\\UNC\\Srv\\Share\\X")) == "\\\\Srv\\Share\\X"


def test_load_resolves_repo_root_before_comparing(tmp_path):
    repo_root = tmp_path / "outra" / ".." / "repo"

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: str(tmp_path / "repo" / "dados")}, repo_root=repo_root)

    assert "inside the repository" in str(error.value)


def test_load_accepts_home_sibling_with_same_name_prefix(tmp_path):
    repo = tmp_path / "repo"

    result = load({HOME_VAR: str(tmp_path / "repo-dados")}, repo_root=repo)

    assert result.home == (tmp_path / "repo-dados").resolve()


def test_load_accepts_parent_of_repo(tmp_path):
    repo = tmp_path / "repo"

    result = load({HOME_VAR: str(tmp_path)}, repo_root=repo)

    assert result.home == tmp_path.resolve()


def test_load_discovers_repo_root_from_package_location(monkeypatch):
    monkeypatch.setenv(HOME_VAR, str(REAL_REPO_ROOT))

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load()

    assert "repository root" in str(error.value)
    assert str(REAL_REPO_ROOT) in str(error.value)


def test_load_discovers_repo_root_rejects_home_inside_real_repo(monkeypatch):
    monkeypatch.setenv(HOME_VAR, str(REAL_REPO_ROOT / "dados"))

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load()

    assert "inside the repository" in str(error.value)


def test_find_repo_root_returns_first_ancestor_with_pyproject(tmp_path):
    outer = tmp_path / "outer"
    inner = outer / "inner"
    nested = inner / "src" / "pkg"
    nested.mkdir(parents=True)
    (outer / "pyproject.toml").write_text("", encoding="utf-8")
    (inner / "pyproject.toml").write_text("", encoding="utf-8")

    assert config.find_repo_root(nested / "mod.py") == inner.resolve()


def test_find_repo_root_finds_real_repo_from_config_module():
    assert config.find_repo_root(Path(config.__file__)) == REAL_REPO_ROOT


def test_find_repo_root_raises_when_no_pyproject_is_found(tmp_path, monkeypatch):
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    monkeypatch.setattr(config, "_ROOT_MARKER", "marcador-que-nao-existe.toml")

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        config.find_repo_root(nested / "mod.py")

    assert "repository root" in str(error.value)


def test_load_propagates_error_when_repo_root_cannot_be_found(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_ROOT_MARKER", "marcador-que-nao-existe.toml")

    with pytest.raises(ConfigError, match="repository root"):
        load({HOME_VAR: str(tmp_path / "dados")})


def test_load_error_messages_name_the_variable(tmp_path, repo):
    cases = {
        "ausente": {},
        "vazia": {HOME_VAR: ""},
        "relativa": {HOME_VAR: "dados"},
        "raiz": {HOME_VAR: str(repo)},
        "dentro": {HOME_VAR: str(repo / "dados")},
    }
    for label, environ in cases.items():
        with pytest.raises(ConfigError) as error:
            load(environ, repo_root=repo)
        assert HOME_VAR in str(error.value), label


class RecordingEnviron(Mapping[str, str]):
    """Mapeamento que registra cada chave consultada."""

    def __init__(self, data: dict[str, str]):
        self._data = data
        self.accessed: set[str] = set()

    def __getitem__(self, key: str) -> str:
        self.accessed.add(key)
        return self._data[key]

    def __contains__(self, key: object) -> bool:
        self.accessed.add(str(key))
        return key in self._data

    def __iter__(self) -> Iterator[str]:
        self.accessed.update(self._data)
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)


def test_load_reads_only_the_home_and_model_variables(tmp_path, repo):
    environ = RecordingEnviron(
        {HOME_VAR: str(tmp_path / "dados"), "ANTHROPIC_API_KEY": "sentinel-must-not-be-read"}
    )

    load(environ, repo_root=repo)

    assert environ.accessed <= {
        HOME_VAR,
        "LLM_MEMORY_EXTRACTION_MODEL",
        "LLM_MEMORY_CONSOLIDATION_MODEL",
    }
    assert "ANTHROPIC_API_KEY" not in environ.accessed


def test_load_errors_never_expose_other_variables(tmp_path, repo):
    secret = "sentinel-secret-must-not-appear"
    cases = [
        {"ANTHROPIC_API_KEY": secret},
        {HOME_VAR: "", "ANTHROPIC_API_KEY": secret},
        {HOME_VAR: "dados", "ANTHROPIC_API_KEY": secret},
        {HOME_VAR: str(repo), "ANTHROPIC_API_KEY": secret},
        {HOME_VAR: str(repo / "dados"), "ANTHROPIC_API_KEY": secret},
    ]
    for environ in cases:
        with pytest.raises(ConfigError) as error:
            load(environ, repo_root=repo)
        assert secret not in str(error.value)


# ============================================================ M2.3.4: modelo e chave do `.env`

MODEL_VAR = "LLM_MEMORY_EXTRACTION_MODEL"
KEY_VAR = "ANTHROPIC_API_KEY"
FAKE_KEY = "sk-ant-fake-dotenv-key-must-not-appear"


def test_extraction_model_defaults_to_haiku(tmp_path, repo):
    result = load({HOME_VAR: str(tmp_path / "dados")}, repo_root=repo)

    assert result.extraction_model == "claude-haiku-5-5"


def test_extraction_model_comes_from_the_variable(tmp_path, repo):
    result = load({HOME_VAR: str(tmp_path / "dados"), MODEL_VAR: "claude-x-1"}, repo_root=repo)

    assert result.extraction_model == "claude-x-1"


@pytest.mark.parametrize("value", ["", "   ", "claude x", " claude", "claude\t"])
def test_extraction_model_empty_or_with_whitespace_is_a_config_error(tmp_path, repo, value):
    with pytest.raises(ConfigError, match=MODEL_VAR):
        load({HOME_VAR: str(tmp_path / "dados"), MODEL_VAR: value}, repo_root=repo)


CONSOLIDATION_VAR = "LLM_MEMORY_CONSOLIDATION_MODEL"


def test_consolidation_model_defaults_to_sonnet(tmp_path, repo):
    result = load({HOME_VAR: str(tmp_path / "dados")}, repo_root=repo)

    assert result.consolidation_model == "claude-haiku-5-5"  # D18 alterada em 18/12/2026


def test_consolidation_model_comes_from_its_own_variable(tmp_path, repo):
    environ = {HOME_VAR: str(tmp_path / "dados"), CONSOLIDATION_VAR: "claude-y-2"}

    result = load(environ, repo_root=repo)

    assert result.consolidation_model == "claude-y-2"
    assert result.extraction_model == "claude-haiku-5-5"


def test_the_two_model_variables_are_independent(tmp_path, repo):
    environ = {HOME_VAR: str(tmp_path / "dados"), MODEL_VAR: "claude-x-1"}

    result = load(environ, repo_root=repo)

    assert (result.extraction_model, result.consolidation_model) == (
        "claude-x-1",
        "claude-haiku-5-5",
    )


@pytest.mark.parametrize("value", ["", "   ", "claude x", " claude", "claude\t"])
def test_consolidation_model_empty_or_with_whitespace_is_a_config_error(tmp_path, repo, value):
    with pytest.raises(ConfigError, match=CONSOLIDATION_VAR):
        load({HOME_VAR: str(tmp_path / "dados"), CONSOLIDATION_VAR: value}, repo_root=repo)


def test_load_does_not_touch_the_api_key(tmp_path, repo):
    environ = {HOME_VAR: str(tmp_path / "dados")}
    (tmp_path / "repo").mkdir()
    (tmp_path / "repo" / ".env").write_text(f"{KEY_VAR}={FAKE_KEY}\n", encoding="utf-8")

    load(environ, repo_root=repo)

    assert KEY_VAR not in environ


def write_env(root, content):
    root.mkdir(exist_ok=True)
    (root / ".env").write_text(content, encoding="utf-8")
    return root


def test_dotenv_key_is_copied_when_the_variable_is_missing(tmp_path):
    root = write_env(tmp_path, f"{KEY_VAR}={FAKE_KEY}\n")
    environ = {"OTHER": "x"}

    copied = config.load_api_key_from_dotenv(root, environ)

    assert copied is True
    assert environ == {"OTHER": "x", KEY_VAR: FAKE_KEY}


def test_a_defined_variable_wins_over_the_dotenv(tmp_path):
    root = write_env(tmp_path, f"{KEY_VAR}={FAKE_KEY}\n")
    environ = {KEY_VAR: "from-the-environment"}

    copied = config.load_api_key_from_dotenv(root, environ)

    assert copied is False
    assert environ[KEY_VAR] == "from-the-environment"


def test_another_variable_is_copied_alone_and_the_defined_one_still_wins(tmp_path):
    root = write_env(tmp_path, f"{KEY_VAR}={FAKE_KEY}\nOPENROUTER_API_KEY='or-key'\n")
    environ = {}

    assert config.load_api_key_from_dotenv(root, environ, config.OPENROUTER_KEY_VAR) is True
    assert environ == {"OPENROUTER_API_KEY": "or-key"}  # só a pedida
    environ["OPENROUTER_API_KEY"] = "from-the-environment"
    assert config.load_api_key_from_dotenv(root, environ, config.OPENROUTER_KEY_VAR) is False
    assert environ["OPENROUTER_API_KEY"] == "from-the-environment"


def test_a_missing_dotenv_is_not_an_error(tmp_path):
    environ = {}

    assert config.load_api_key_from_dotenv(tmp_path, environ) is False
    assert environ == {}


@pytest.mark.parametrize(
    "content", ["", "# only a comment\n\nOTHER=1\n", f"{KEY_VAR}=\n", "junk\n"]
)
def test_a_dotenv_without_the_line_is_not_an_error(tmp_path, content):
    root = write_env(tmp_path, content)
    environ = {}

    assert config.load_api_key_from_dotenv(root, environ) is False
    assert environ == {}


@pytest.mark.parametrize(
    "line",
    [
        f"{KEY_VAR}={FAKE_KEY}",
        f'{KEY_VAR}="{FAKE_KEY}"',
        f"{KEY_VAR}='{FAKE_KEY}'",
        f"  {KEY_VAR} = {FAKE_KEY}  ",
    ],
)
def test_dotenv_parsing_handles_quotes_and_spaces(tmp_path, line):
    root = write_env(tmp_path, f"# comment\n\nOTHER=1\n{line}\nLATER=2\n")
    environ = {}

    config.load_api_key_from_dotenv(root, environ)

    assert environ == {KEY_VAR: FAKE_KEY}


def test_dotenv_with_a_bom_and_crlf_is_read(tmp_path):
    (tmp_path / ".env").write_bytes(f"﻿OTHER=1\r\n{KEY_VAR}={FAKE_KEY}\r\n".encode())
    environ = {}

    config.load_api_key_from_dotenv(tmp_path, environ)

    assert environ == {KEY_VAR: FAKE_KEY}


def test_an_unreadable_dotenv_is_a_config_error_without_content(tmp_path):
    (tmp_path / ".env").mkdir()

    with pytest.raises(ConfigError, match="could not read") as error:
        config.load_api_key_from_dotenv(tmp_path, {})

    assert FAKE_KEY not in str(error.value)


def test_a_dotenv_that_is_not_utf8_is_a_config_error_without_content(tmp_path):
    (tmp_path / ".env").write_bytes(f"{KEY_VAR}={FAKE_KEY}\xff".encode("latin-1"))

    with pytest.raises(ConfigError, match="not valid UTF-8") as error:
        config.load_api_key_from_dotenv(tmp_path, {})

    assert FAKE_KEY not in str(error.value)


def test_the_key_value_is_never_printed(tmp_path, capsys):
    root = write_env(tmp_path, f"{KEY_VAR}={FAKE_KEY}\n")

    config.load_api_key_from_dotenv(root, {})

    captured = capsys.readouterr()
    assert FAKE_KEY not in captured.out + captured.err


def test_load_models_does_not_need_the_home_variable():
    assert load_models({}) == ("claude-haiku-5-5", "claude-haiku-5-5")


def test_load_models_reads_the_two_model_variables():
    environ = {
        "LLM_MEMORY_EXTRACTION_MODEL": "modelo-a",
        "LLM_MEMORY_CONSOLIDATION_MODEL": "modelo-b",
    }

    assert load_models(environ) == ("modelo-a", "modelo-b")


def test_load_models_reads_the_process_environment_by_default(monkeypatch):
    monkeypatch.setenv("LLM_MEMORY_EXTRACTION_MODEL", "modelo-env")
    monkeypatch.delenv("LLM_MEMORY_CONSOLIDATION_MODEL", raising=False)

    assert load_models() == ("modelo-env", "claude-haiku-5-5")


@pytest.mark.parametrize(
    "variable", ["LLM_MEMORY_EXTRACTION_MODEL", "LLM_MEMORY_CONSOLIDATION_MODEL"]
)
@pytest.mark.parametrize("value", ["", "dois nomes"])
def test_load_models_refuses_an_empty_name_or_one_with_whitespace(variable, value):
    with pytest.raises(ConfigError, match=variable):
        load_models({variable: value})


def test_within_repository_is_true_for_the_root_and_for_anything_below_it(tmp_path):
    repo = tmp_path / "repo"

    assert within_repository(repo, repo)
    assert within_repository(repo / "saida", repo)
    assert within_repository(repo / "a" / ".." / "b", repo)


def test_within_repository_is_false_outside_the_root(tmp_path):
    repo = tmp_path / "repo"

    assert not within_repository(tmp_path / "saida", repo)
    assert not within_repository(tmp_path / "repo-saida", repo)  # mesmo prefixo, outra pasta
    assert not within_repository(tmp_path, repo)  # o pai


@windows_only
def test_within_repository_ignores_case(tmp_path):
    assert within_repository(tmp_path / "REPO" / "Saida", tmp_path / "Repo")


def test_answer_model_defaults_to_sonnet_and_comes_from_its_variable():
    assert load_answer_model({}) == "claude-sonnet-5-5"
    assert load_answer_model({"LLM_MEMORY_ANSWER_MODEL": "claude-z-3"}) == "claude-z-3"


def test_answer_model_reads_the_process_environment_by_default(monkeypatch):
    monkeypatch.setenv("LLM_MEMORY_ANSWER_MODEL", "modelo-env")

    assert load_answer_model() == "modelo-env"


@pytest.mark.parametrize("value", ["", "   ", "dois nomes"])
def test_answer_model_empty_or_with_whitespace_is_a_config_error(value):
    with pytest.raises(ConfigError, match="LLM_MEMORY_ANSWER_MODEL"):
        load_answer_model({"LLM_MEMORY_ANSWER_MODEL": value})
