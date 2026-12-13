import dataclasses
import os
from collections.abc import Iterator, Mapping
from pathlib import Path

import pytest

from llm_memory import config
from llm_memory.config import ConfigError, load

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


def home_with_length(tmp_path: Path, length: int) -> Path:
    """Pasta fora do repositório cujo caminho resolvido tem exatamente `length` caracteres."""
    base = tmp_path.resolve()
    name_length = length - len(str(base)) - 1
    assert name_length >= 1, f"{base} já é longo demais para o teste"
    home = base / ("d" * name_length)
    assert len(str(home)) == length
    return home


def test_load_accepts_home_with_exactly_120_characters(tmp_path, repo):
    home = home_with_length(tmp_path, config.MAX_HOME_LENGTH)

    result = load({HOME_VAR: str(home)}, repo_root=repo)

    assert config.MAX_HOME_LENGTH == 120
    assert result.home == home


def test_load_rejects_home_with_more_than_120_characters(tmp_path, repo):
    home = home_with_length(tmp_path, config.MAX_HOME_LENGTH + 1)

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: str(home)}, repo_root=repo)

    assert "at most 120 characters" in str(error.value)
    assert "has 121" in str(error.value)


def test_load_counts_the_length_after_resolving_dotdot(tmp_path, repo):
    # Escrito com 125 caracteres, mas resolve para 120: vale o caminho resolvido.
    home = home_with_length(tmp_path, config.MAX_HOME_LENGTH)
    value = str(home.parent / "xx" / ".." / home.name)
    assert len(value) > config.MAX_HOME_LENGTH

    result = load({HOME_VAR: value}, repo_root=repo)

    assert result.home == home


def test_load_does_not_truncate_a_long_home(tmp_path, repo):
    home = home_with_length(tmp_path, 200)

    with pytest.raises(ConfigError, match=HOME_VAR):
        load({HOME_VAR: str(home)}, repo_root=repo)

    assert not home.exists()


@windows_only
def test_load_does_not_count_the_extended_length_prefix(tmp_path, repo):
    home = home_with_length(tmp_path, config.MAX_HOME_LENGTH)

    result = load({HOME_VAR: "\\\\?\\" + str(home)}, repo_root=repo)

    assert config._plain(result.home) == str(home)


@windows_only
def test_load_rejects_121_characters_even_with_the_extended_length_prefix(tmp_path, repo):
    home = home_with_length(tmp_path, config.MAX_HOME_LENGTH + 1)

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: "\\\\?\\" + str(home)}, repo_root=repo)

    assert "has 121" in str(error.value)


def test_load_repository_rules_come_before_the_length_rule(repo):
    # Mensagem mais útil: uma pasta longa dentro do repositório é recusada por estar dentro.
    value = str(repo / ("d" * 200))

    with pytest.raises(ConfigError, match=HOME_VAR) as error:
        load({HOME_VAR: value}, repo_root=repo)

    assert "inside the repository" in str(error.value)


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


def test_load_reads_only_the_home_variable(tmp_path, repo):
    environ = RecordingEnviron(
        {HOME_VAR: str(tmp_path / "dados"), "ANTHROPIC_API_KEY": "sentinel-must-not-be-read"}
    )

    load(environ, repo_root=repo)

    assert environ.accessed == {HOME_VAR}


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
