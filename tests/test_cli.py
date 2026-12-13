import os
import runpy
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

import llm_memory
from llm_memory import cli
from llm_memory.config import ConfigError, load

HOME_VAR = "LLM_MEMORY_HOME"
REPO_ROOT = Path(__file__).resolve().parents[1]
COMMANDS = ("ingest", "consolidate", "check", "serve")


@pytest.fixture
def valid_home(tmp_path, monkeypatch) -> Path:
    home = tmp_path / "dados"
    monkeypatch.setenv(HOME_VAR, str(home))
    return home


@pytest.fixture
def missing_home(monkeypatch) -> None:
    monkeypatch.delenv(HOME_VAR, raising=False)


def test_main_version_prints_package_version_and_exits_zero(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])

    captured = capsys.readouterr()
    assert exit_info.value.code == 0
    assert captured.out.strip() == llm_memory.__version__
    assert captured.err == ""


def test_main_version_does_not_need_configuration(missing_home, capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])

    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == llm_memory.__version__


def test_main_help_lists_the_four_subcommands_and_exits_zero(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--help"])

    captured = capsys.readouterr()
    assert exit_info.value.code == 0
    for command in COMMANDS:
        assert command in captured.out
    assert "--version" in captured.out
    assert captured.err == ""


def test_main_help_does_not_need_configuration(missing_home, capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["-h"])

    assert exit_info.value.code == 0
    assert "ingest" in capsys.readouterr().out


@pytest.mark.parametrize("command", COMMANDS)
def test_subcommand_help_exits_zero(command, capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main([command, "--help"])

    captured = capsys.readouterr()
    assert exit_info.value.code == 0
    assert "not implemented" in captured.out


@pytest.mark.parametrize("command", COMMANDS)
def test_subcommand_with_valid_config_returns_2_and_reports_not_implemented(
    command, valid_home, capsys
):
    code = cli.main([command])

    captured = capsys.readouterr()
    assert code == 2
    assert captured.err == f"{command}: not implemented (E1–E4)\n"
    assert captured.out == ""


@pytest.mark.parametrize("command", COMMANDS)
def test_subcommand_with_missing_config_returns_1_and_reports_the_variable(
    command, missing_home, capsys
):
    code = cli.main([command])

    captured = capsys.readouterr()
    assert code == 1
    assert HOME_VAR in captured.err
    assert "not implemented" not in captured.err
    assert captured.out == ""


@pytest.mark.parametrize("command", COMMANDS)
def test_subcommand_with_home_inside_repo_returns_1(command, monkeypatch, capsys):
    monkeypatch.setenv(HOME_VAR, str(REPO_ROOT / "dados"))

    code = cli.main([command])

    captured = capsys.readouterr()
    assert code == 1
    assert HOME_VAR in captured.err
    assert "inside the repository" in captured.err
    assert "not implemented" not in captured.err


@pytest.mark.parametrize("command", COMMANDS)
def test_subcommand_with_relative_home_returns_1(command, monkeypatch, capsys):
    monkeypatch.setenv(HOME_VAR, "dados")

    code = cli.main([command])

    captured = capsys.readouterr()
    assert code == 1
    assert "absolute path" in captured.err
    assert captured.out == ""


def test_invalid_config_message_is_the_config_error_message(monkeypatch, capsys):
    monkeypatch.setenv(HOME_VAR, "dados")
    with pytest.raises(ConfigError) as expected:
        load()

    code = cli.main(["check"])

    assert code == 1
    assert capsys.readouterr().err == f"{expected.value}\n"


def test_subcommand_does_not_create_the_data_folder(valid_home):
    cli.main(["ingest"])

    assert not valid_home.exists()


def test_main_without_subcommand_prints_help_and_returns_2(valid_home, capsys):
    code = cli.main([])

    captured = capsys.readouterr()
    assert code == 2
    for command in COMMANDS:
        assert command in captured.err
    assert captured.out == ""


def test_main_without_subcommand_returns_2_even_with_invalid_config(missing_home, capsys):
    code = cli.main([])

    assert code == 2
    assert HOME_VAR not in capsys.readouterr().err


def test_main_unknown_subcommand_exits_2_without_loading_config(missing_home, capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["inexistente"])

    assert exit_info.value.code == 2
    assert HOME_VAR not in capsys.readouterr().err


def test_main_reads_arguments_from_sys_argv_by_default(valid_home, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["llm-memory", "serve"])

    assert cli.main() == 2
    assert "serve: not implemented" in capsys.readouterr().err


def test_python_dash_m_runs_main_and_exits_with_its_code(valid_home, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["llm_memory", "check"])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("llm_memory", run_name="__main__")

    assert exit_info.value.code == 2
    assert "check: not implemented" in capsys.readouterr().err


def test_python_dash_m_subprocess_prints_version():
    env = {**os.environ, "PYTHONUTF8": "1"}

    result = subprocess.run(
        [sys.executable, "-m", "llm_memory", "--version"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == llm_memory.__version__


def _run_redirected(args, home):
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in {"PYTHONUTF8", "PYTHONIOENCODING"}
    }
    env[HOME_VAR] = home
    return subprocess.run(
        [sys.executable, "-m", "llm_memory", *args], capture_output=True, env=env, check=False
    )


def test_output_is_utf8_when_redirected(tmp_path):
    result = _run_redirected(["check"], str(tmp_path / "dados"))

    assert result.returncode == 2
    assert result.stderr.decode("utf-8").splitlines() == ["check: not implemented (E1–E4)"]


def test_error_message_with_non_ascii_path_is_utf8_when_redirected():
    result = _run_redirected(["check"], "memória")

    assert result.returncode == 1
    assert "'memória'" in result.stderr.decode("utf-8")


def test_pyproject_declares_the_llm_memory_script():
    with (REPO_ROOT / "pyproject.toml").open("rb") as file:
        pyproject = tomllib.load(file)

    assert pyproject["project"]["scripts"] == {"llm-memory": "llm_memory.cli:main"}
    assert pyproject["project"]["readme"] == "README.md"
    assert (REPO_ROOT / "README.md").is_file()
