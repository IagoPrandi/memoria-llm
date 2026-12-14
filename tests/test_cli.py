import os
import runpy
import sqlite3
import subprocess
import sys
import tomllib
from contextlib import closing
from pathlib import Path

import pytest

import llm_memory
from llm_memory import cli
from llm_memory.config import ConfigError, load
from llm_memory.storage import Layout, Store, Trigger

HOME_VAR = "LLM_MEMORY_HOME"
REPO_ROOT = Path(__file__).resolve().parents[1]
COMMANDS = ("ingest", "consolidate", "check", "serve")
SKELETONS = ("serve",)  # `check` é real desde a E1, `ingest` desde a E2 e `consolidate` desde a E3


@pytest.fixture
def valid_home(tmp_path, monkeypatch) -> Path:
    home = tmp_path / "dados"
    monkeypatch.setenv(HOME_VAR, str(home))
    return home


@pytest.fixture
def missing_home(monkeypatch) -> None:
    monkeypatch.delenv(HOME_VAR, raising=False)


@pytest.fixture
def initialized_home(valid_home) -> Path:
    """Pasta de dados com `memory.db` criado (o que um comando de gravação faz)."""
    Store.open(Layout(valid_home)).close()
    return valid_home


def add_orphan_trigger(home: Path) -> None:
    """Defeito de propósito: `trigger` de um `id` que não é `head` nem está em `memories`."""
    with Store.open(Layout(home)) as store:
        event_id = store.add_event("e", None, None, "2026-12-13T00:00:00Z")
    with closing(sqlite3.connect(home / "memory.db", isolation_level=None)) as conn:
        orphan = conn.execute("INSERT INTO memory_ids DEFAULT VALUES").lastrowid
        conn.execute(
            "INSERT INTO triggers (event_id, memory_id, excerpts) VALUES (?, ?, '[]')",
            (event_id, orphan),
        )


def command_argv(command: str) -> list[str]:
    """Argumentos mínimos do comando; `ingest` exige o `FILE`."""
    return [command, "entrada.txt"] if command == "ingest" else [command]


def tree(home: Path) -> list[str]:
    return sorted(path.relative_to(home).as_posix() for path in home.rglob("*"))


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


@pytest.mark.parametrize("command", SKELETONS)
def test_skeleton_subcommand_help_says_not_implemented(command, capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main([command, "--help"])

    captured = capsys.readouterr()
    assert exit_info.value.code == 0
    assert "not implemented" in captured.out


def test_check_help_exits_zero_and_no_longer_says_not_implemented(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["check", "--help"])

    captured = capsys.readouterr()
    assert exit_info.value.code == 0
    assert "integrity" in captured.out
    assert "not implemented" not in captured.out


def test_main_help_no_longer_says_that_check_is_not_implemented(capsys):
    with pytest.raises(SystemExit):
        cli.main(["--help"])

    check_line = next(line for line in capsys.readouterr().out.splitlines() if " check " in line)
    assert "not implemented" not in check_line


@pytest.mark.parametrize("command", SKELETONS)
def test_skeleton_subcommand_with_valid_config_returns_2_and_reports_not_implemented(
    command, valid_home, capsys
):
    code = cli.main(command_argv(command))

    captured = capsys.readouterr()
    assert code == 2
    assert captured.err == f"{command}: not implemented (E3–E4)\n"
    assert captured.out == ""


@pytest.mark.parametrize("command", COMMANDS)
def test_subcommand_with_missing_config_returns_1_and_reports_the_variable(
    command, missing_home, capsys
):
    code = cli.main(command_argv(command))

    captured = capsys.readouterr()
    assert code == 1
    assert HOME_VAR in captured.err
    assert "not implemented" not in captured.err
    assert captured.out == ""


@pytest.mark.parametrize("command", COMMANDS)
def test_subcommand_with_home_inside_repo_returns_1(command, monkeypatch, capsys):
    monkeypatch.setenv(HOME_VAR, str(REPO_ROOT / "dados"))

    code = cli.main(command_argv(command))

    captured = capsys.readouterr()
    assert code == 1
    assert HOME_VAR in captured.err
    assert "inside the repository" in captured.err
    assert "not implemented" not in captured.err


@pytest.mark.parametrize("command", COMMANDS)
def test_subcommand_with_relative_home_returns_1(command, monkeypatch, capsys):
    monkeypatch.setenv(HOME_VAR, "dados")

    code = cli.main(command_argv(command))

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


@pytest.mark.parametrize("command", [c for c in COMMANDS if c != "consolidate"])
def test_subcommand_does_not_create_the_data_folder(command, valid_home):
    # `consolidate` abre o `Store` como o `ingest` (cria o banco vazio): `test_cli_consolidate.py`.
    cli.main(command_argv(command))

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
    monkeypatch.setattr(sys, "argv", ["llm_memory", "serve"])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("llm_memory", run_name="__main__")

    assert exit_info.value.code == 2
    assert "serve: not implemented" in capsys.readouterr().err


def test_python_dash_m_runs_check_and_exits_with_its_code(initialized_home, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["llm_memory", "check"])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("llm_memory", run_name="__main__")

    assert exit_info.value.code == 0
    assert capsys.readouterr().out == "check: no problems found\n"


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
    result = _run_redirected(["serve"], str(tmp_path / "dados"))

    assert result.returncode == 2
    assert result.stderr.decode("utf-8").splitlines() == ["serve: not implemented (E3–E4)"]


def test_error_message_with_non_ascii_path_is_utf8_when_redirected():
    result = _run_redirected(["check"], "memória")

    assert result.returncode == 1
    assert "'memória'" in result.stderr.decode("utf-8")


def test_check_problem_lines_are_utf8_on_stdout_when_redirected(tmp_path):
    home = tmp_path / "memória"
    add_orphan_trigger(home)

    result = _run_redirected(["check"], str(home))

    assert result.returncode == 3
    lines = result.stdout.decode("utf-8").splitlines()
    assert [line.split(":")[0] for line in lines] == ["orphan_trigger"]
    assert result.stderr == b""


def test_check_with_no_problems_prints_on_stdout_when_redirected(tmp_path):
    home = tmp_path / "dados"
    Store.open(Layout(home)).close()

    result = _run_redirected(["check"], str(home))

    assert result.returncode == 0
    assert result.stdout.decode("utf-8") == "check: no problems found" + os.linesep
    assert result.stderr == b""


def test_pyproject_declares_the_llm_memory_script():
    with (REPO_ROOT / "pyproject.toml").open("rb") as file:
        pyproject = tomllib.load(file)

    assert pyproject["project"]["scripts"] == {"llm-memory": "llm_memory.cli:main"}


# ---------------------------------------------------------------------- check (PRD E1, §5.10)


def test_check_with_no_problems_prints_the_message_on_stdout_and_returns_0(
    initialized_home, capsys
):
    code = cli.main(["check"])

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == "check: no problems found\n"
    assert captured.err == ""


def test_check_with_one_problem_prints_one_line_on_stdout_and_returns_3(initialized_home, capsys):
    add_orphan_trigger(initialized_home)

    code = cli.main(["check"])

    captured = capsys.readouterr()
    assert code == 3
    assert captured.out.splitlines() == [
        "orphan_trigger: memory 1 has triggers for events [1] but is neither a head nor in memories"
    ]
    assert captured.err == ""


def test_check_with_several_problems_prints_one_per_line_in_order_and_returns_3(
    initialized_home, capsys
):
    with Store.open(Layout(initialized_home)) as store:
        event_id = store.add_event("e", None, None, "2026-12-13T00:00:00Z")
        head = store.create_head("t", triggers=[Trigger(event_id, ("x",))])
    with closing(sqlite3.connect(initialized_home / "memory.db")) as conn:
        conn.execute("INSERT INTO memories (id, title, isolated) VALUES (?, 't', 1)", (head,))
        conn.commit()
    add_orphan_trigger(initialized_home)

    code = cli.main(["check"])

    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    assert code == 3
    assert [line.split(":")[0] for line in lines] == ["head_in_depths", "orphan_trigger"]
    assert lines[0] == f"head_in_depths: head {head} is also in memories"
    assert captured.err == ""


def test_check_reports_a_hot_journal_with_its_code(initialized_home, capsys):
    (initialized_home / "memory.db-journal").write_bytes(b"journal bytes")

    code = cli.main(["check"])

    captured = capsys.readouterr()
    assert code == 3
    assert captured.out.startswith("hot_journal: memory.db-journal exists")
    assert captured.err == ""


def test_check_with_a_missing_data_folder_returns_1_on_stderr_and_creates_nothing(
    valid_home, capsys
):
    code = cli.main(["check"])

    captured = capsys.readouterr()
    assert code == 1
    assert captured.err == f"data folder does not exist: {valid_home.resolve()}\n"
    assert captured.out == ""
    assert not valid_home.exists()


def test_check_with_a_missing_database_returns_1_on_stderr_and_creates_nothing(valid_home, capsys):
    valid_home.mkdir()

    code = cli.main(["check"])

    captured = capsys.readouterr()
    assert code == 1
    assert captured.err == f"not initialized: memory.db not found in {valid_home.resolve()}\n"
    assert captured.out == ""
    assert tree(valid_home) == []


def test_check_with_an_invalid_configuration_returns_1_on_stderr(monkeypatch, capsys):
    monkeypatch.setenv(HOME_VAR, "dados")

    code = cli.main(["check"])

    captured = capsys.readouterr()
    assert code == 1
    assert "absolute path" in captured.err
    assert captured.out == ""


def test_check_does_not_alter_the_data_folder(initialized_home, capsys):
    add_orphan_trigger(initialized_home)
    before = {
        path.relative_to(initialized_home).as_posix(): path.read_bytes()
        for path in initialized_home.rglob("*")
        if path.is_file()
    }

    cli.main(["check"])

    after = {
        path.relative_to(initialized_home).as_posix(): path.read_bytes()
        for path in initialized_home.rglob("*")
        if path.is_file()
    }
    assert after == before
    assert "memory.db-journal" not in tree(initialized_home)


@pytest.mark.parametrize("command", SKELETONS)
def test_skeleton_commands_do_not_run_check(command, initialized_home, capsys):
    add_orphan_trigger(initialized_home)

    code = cli.main(command_argv(command))

    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err == f"{command}: not implemented (E3–E4)\n"
