"""`llm-memory ask` (PRD E7, §5.3, M7.4): o contrato da CLI (códigos, `stdout`, `stderr`).

`FakeClient` injetado, rede bloqueada. As regras do *harness* (turnos, conferência) são do
`test_harness.py`; aqui só o que a CLI promete.
"""

import datetime
from pathlib import Path

import pytest

from llm_memory import cli
from llm_memory.llm import FakeClient, LLMError, scripted_turn
from llm_memory.storage import Layout, Store

pytestmark = pytest.mark.usefixtures("block_network")

HOME_VAR = "LLM_MEMORY_HOME"
ANSWER_VAR = "LLM_MEMORY_ANSWER_MODEL"
TODAY = datetime.date(2026, 12, 14)
OPEN_MEMORY = scripted_turn(tool_calls=[("open_memory", {"id": 1})])


@pytest.fixture
def home(tmp_path, monkeypatch) -> Path:
    monkeypatch.delenv(ANSWER_VAR, raising=False)
    path = tmp_path / "dados"
    monkeypatch.setenv(HOME_VAR, str(path))
    with Store.open(Layout(path)) as store:
        store.add_event_with_heads(
            "Ana mora no Rio.",
            None,
            None,
            "2026-12-13T00:00:00Z",
            [("Ana lives in Rio.", "d", ["Ana"], False)],
        )
    return path


def run_ask(tmp_path, replies, *args, models=None):
    """Roda `ask`; devolve o código e o `FakeClient` (que registra as chamadas)."""
    client = FakeClient(replies)

    def factory(model):
        if models is not None:
            models.append(model)
        return client

    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    code = cli.main(["ask", "Where does Ana live?", *args], client_factory=factory, repo_root=repo)
    return code, client


def test_ask_prints_only_the_checked_answer_and_a_usage_line(home, tmp_path, capsys):
    replies = [scripted_turn("Rio (first)"), scripted_turn("Rio, checked")]

    code, _ = run_ask(tmp_path, replies)

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == "Rio, checked\n"
    assert captured.err == (
        "ask: read 1 turns, check 1 turns, 0 tool calls, 200 input tokens, 20 output tokens\n"
    )


@pytest.mark.parametrize(
    ("replies", "phase"),
    [
        ([OPEN_MEMORY] * 6, "read"),
        ([scripted_turn("first answer"), *[OPEN_MEMORY] * 4], "check"),
    ],
)
def test_ask_at_the_turn_limit_exits_7_with_the_phase_and_no_answer(
    home, tmp_path, capsys, replies, phase
):
    code, _ = run_ask(tmp_path, replies)

    captured = capsys.readouterr()
    assert code == cli.EXIT_TURN_LIMIT == 7
    assert captured.out == ""  # nunca a resposta inicial
    assert f"turn limit reached in the {phase} phase" in captured.err


@pytest.mark.parametrize("value", ["2024-13-40", "ontem", "20240115", "2024-1-5", ""])
def test_ask_with_an_invalid_date_is_a_usage_error(home, tmp_path, capsys, value):
    with pytest.raises(SystemExit) as stop:
        run_ask(tmp_path, [], "--date", value)

    assert stop.value.code == 2
    assert "YYYY-MM-DD" in capsys.readouterr().err


def first_message(client: FakeClient) -> str:
    return client.calls[0]["messages"][0]["content"]


def test_ask_without_a_date_gives_the_harness_todays_local_date(home, tmp_path):
    replies = [scripted_turn("a"), scripted_turn("b")]
    client = FakeClient(replies)

    cli.main(
        ["ask", "Where does Ana live?"],
        client_factory=lambda model: client,
        repo_root=tmp_path,
        today=lambda: TODAY,
    )

    assert first_message(client).startswith("Today is 2026-12-14T00:00:00.")


def test_ask_with_a_date_gives_the_harness_that_date(home, tmp_path):
    _, client = run_ask(tmp_path, [scripted_turn("a"), scripted_turn("b")], "--date", "2024-02-29")

    assert first_message(client).startswith("Today is 2024-02-29T00:00:00.")


def test_ask_does_not_change_the_database(home, tmp_path):
    before = (home / "memory.db").read_bytes()
    files = sorted(path.name for path in home.iterdir())
    replies = [OPEN_MEMORY, scripted_turn("first"), scripted_turn("checked")]

    code, _ = run_ask(tmp_path, replies)

    assert code == 0
    assert (home / "memory.db").read_bytes() == before
    assert sorted(path.name for path in home.iterdir()) == files


def test_ask_uses_the_answer_model_variable_with_sonnet_as_default(home, tmp_path, monkeypatch):
    models: list[str] = []
    run_ask(tmp_path, [scripted_turn("a"), scripted_turn("b")], models=models)
    monkeypatch.setenv(ANSWER_VAR, "claude-x-1")
    run_ask(tmp_path, [scripted_turn("a"), scripted_turn("b")], models=models)

    assert models == ["claude-sonnet-5-5", "claude-x-1"]


def test_ask_with_an_invalid_model_variable_exits_1(home, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv(ANSWER_VAR, "")

    code, _ = run_ask(tmp_path, [])

    captured = capsys.readouterr()
    assert code == 1
    assert ANSWER_VAR in captured.err
    assert captured.out == ""


def test_ask_without_a_database_exits_1_and_creates_nothing(tmp_path, monkeypatch, capsys):
    path = tmp_path / "vazio"
    monkeypatch.setenv(HOME_VAR, str(path))
    monkeypatch.delenv(ANSWER_VAR, raising=False)

    code, _ = run_ask(tmp_path, [])

    assert code == 1
    assert "database not found" in capsys.readouterr().err
    assert not path.exists()


def test_ask_with_an_llm_error_exits_1_without_an_answer(home, tmp_path, capsys):
    code, _ = run_ask(tmp_path, [LLMError("no credentials")])

    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert "no credentials" in captured.err


def test_ask_help_says_the_answer_is_checked(capsys):
    with pytest.raises(SystemExit):
        cli.main(["ask", "--help"])

    out = " ".join(capsys.readouterr().out.split())
    assert "checked before it is printed" in out
    assert "--date" in out


def test_eval_help_names_the_four_conditions(capsys):
    with pytest.raises(SystemExit):
        cli.main(["eval", "--help"])

    out = " ".join(capsys.readouterr().out.split())
    for condition in ("agent_plain", "agent", "agent_checked", "flat_dated"):
        assert condition in out
