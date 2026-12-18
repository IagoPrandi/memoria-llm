"""`llm-memory eval` (PRD E5a, §5.8; PRD E5b, §5.2, M5b.3): `FakeClient` injetado e dados falsos."""

import json
import os
import sys
from pathlib import Path

import pytest

from llm_memory import cli
from llm_memory.evaluation.answer import AGENT, AGENT_CHECKED, AGENT_PLAIN, FLAT_DATED
from llm_memory.evaluation.judge import assignment
from llm_memory.llm import FakeClient, LLMError, scripted_turn

pytestmark = pytest.mark.usefixtures("block_network")

HOME_VAR = "LLM_MEMORY_HOME"
KEY = "sk-ant-fake-key-must-not-appear"
OLD = {
    "title": "The user swims 20 laps.",
    "description": "The user swims 20 laps.",
    "excerpts": ["I swim 20 laps"],
}
NEW = {
    "title": "The user swims 40 laps.",
    "description": "The user swims 40 laps.",
    "excerpts": ["I swim 40 laps"],
}


def record(question_id: str, kind: str = "knowledge-update") -> dict:
    return {
        "question_id": question_id,
        "question_type": kind,
        "question": "How many laps do I swim now?",
        "answer": "40",
        "question_date": "2023/07/01 (Sat) 09:00",
        "haystack_dates": ["2023/05/02 (Tue) 07:15", "2023/06/20 (Tue) 18:30"],
        "haystack_session_ids": [f"{question_id}_old", f"{question_id}_new"],
        "haystack_sessions": [
            [{"role": "user", "content": "I swim 20 laps at the pool.", "has_answer": True}],
            [{"role": "user", "content": "I swim 40 laps at the pool now.", "has_answer": True}],
        ],
    }


@pytest.fixture
def dataset_file(tmp_path) -> Path:
    """A seleção da D-E5a-3 (`q01`..`q18` e `q19_abs`, `q20_abs`), `q25` fora dela e `s01`, de
    outro tipo."""
    ids = [f"q{n:02d}" for n in range(1, 19)] + ["q19_abs", "q20_abs", "q25"]
    records = [record(question_id) for question_id in ids]
    records.append(record("s01", "single-session-user"))
    path = tmp_path / "dataset.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    return root


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    monkeypatch.delenv(HOME_VAR, raising=False)
    monkeypatch.delenv("LLM_MEMORY_EXTRACTION_MODEL", raising=False)
    monkeypatch.delenv("LLM_MEMORY_CONSOLIDATION_MODEL", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")  # registra a restauração do ambiente
    monkeypatch.delenv("ANTHROPIC_API_KEY")


def question_replies(question_id: str) -> list[dict]:
    labels = {
        AGENT_PLAIN: "correct",
        AGENT: "correct",
        AGENT_CHECKED: "correct",
        FLAT_DATED: "other_version",
    }
    first, second, third, fourth = assignment(question_id)
    return [
        {"memories": [OLD]},
        {"memories": [NEW]},
        {"links": [{"memory": "2", "related": ["1"]}]},  # consolidation, chamada 1
        {"decisions": [{"memory": "2", "outcome": "supersede", "target": "1"}]},  # chamada 2
        scripted_turn("40 laps."),  # harness sem `triggers`, leitura (`agent_plain`)
        scripted_turn("40 laps."),  # harness sem `triggers`, conferência (`agent_plain`)
        scripted_turn("40 laps."),  # harness, leitura (`agent`)
        scripted_turn("40 laps."),  # harness, conferência (`agent_checked`)
        {"answer": "20 laps."},  # flat_dated
        {
            "label_a": labels[first],
            "label_b": labels[second],
            "label_c": labels[third],
            "label_d": labels[fourth],
            "asks_for": "current",
        },
    ]


def replies_for(*question_ids: str) -> list[dict]:
    return [reply for question_id in question_ids for reply in question_replies(question_id)]


def factory_of(client):
    return lambda model: client


def eval_argv(dataset_file, out, *extra, ceiling="1.0") -> list[str]:
    return ["eval", str(dataset_file), "--out", str(out), "--max-cost-usd", ceiling, *extra]


@pytest.fixture
def out(tmp_path) -> Path:
    return tmp_path / "saida"


def run_cli(argv, client, repo):
    return cli.main(argv, client_factory=factory_of(client), repo_root=repo)


def test_eval_runs_without_llm_memory_home_and_prints_the_table(
    dataset_file, out, repo, monkeypatch, capsys
):
    monkeypatch.setenv(HOME_VAR, "relative/path")  # inválida: o `eval` não a lê
    client = FakeClient(replies_for("q01", "q02"))

    code = run_cli(eval_argv(dataset_file, out, "--limit", "2"), client, repo)

    captured = capsys.readouterr()
    assert code == 0
    assert len(client.calls) == 20  # 10 por pergunta: 2 chamadas do *harness* de 2 turnos cada
    assert "Labels, current questions" in captured.out
    assert "Questions: 2 (2 current value, 0 previous value, 0 abstention)" in captured.out
    assert "Objective O1: met" in captured.out
    assert "Outcomes: merge 0, supersede 2, branch 0, late_event 0, new_root 2 (refusals: 0)" in (
        captured.out
    )
    assert "question q01: done" in captured.err
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["questions"]["total"] == 2
    assert (out / "q01" / "memory.db").is_file()


def test_eval_uses_the_configured_models_and_the_flags_for_reader_and_judge(
    dataset_file, out, repo, monkeypatch
):
    seen: list[str] = []
    shared = FakeClient(replies_for("q01", "q01"))  # um cliente serve os quatro estágios

    def factory(model):
        seen.append(model)
        return shared

    cli.main(eval_argv(dataset_file, out, "--limit", "1"), client_factory=factory, repo_root=repo)
    assert seen == [  # `consolidation` em Haiku (D18 alterada); o juiz padrão é o Sonnet (D-E6-7)
        "claude-haiku-5-5",
        "claude-haiku-5-5",
        "claude-sonnet-5-5",
        "claude-sonnet-5-5",
    ]

    seen.clear()
    monkeypatch.setenv("LLM_MEMORY_EXTRACTION_MODEL", "claude-sonnet-5-5")
    monkeypatch.setenv("LLM_MEMORY_CONSOLIDATION_MODEL", "claude-haiku-5-5")
    cli.main(
        eval_argv(
            dataset_file,
            out.parent / "outra",
            "--limit",
            "1",
            "--answer-model",
            "claude-haiku-5-5",
            "--judge-model",
            "claude-haiku-5-5",
        ),
        client_factory=factory,
        repo_root=repo,
    )
    assert seen == [
        "claude-sonnet-5-5",
        "claude-haiku-5-5",
        "claude-haiku-5-5",
        "claude-haiku-5-5",
    ]


def test_eval_with_a_model_without_a_price_returns_1_and_creates_nothing(
    dataset_file, out, repo, capsys
):
    client = FakeClient([])

    code = run_cli(eval_argv(dataset_file, out, "--answer-model", "claude-opus-9"), client, repo)

    assert code == 1
    assert "no price for model 'claude-opus-9'" in capsys.readouterr().err
    assert client.calls == []
    assert not out.exists()


def test_eval_with_an_invalid_model_variable_returns_1(
    dataset_file, out, repo, monkeypatch, capsys
):
    monkeypatch.setenv("LLM_MEMORY_EXTRACTION_MODEL", "dois nomes")

    code = run_cli(eval_argv(dataset_file, out), FakeClient([]), repo)

    assert code == 1
    assert "LLM_MEMORY_EXTRACTION_MODEL" in capsys.readouterr().err
    assert not out.exists()


@pytest.mark.parametrize("where", ["saida", "", "saida/fundo/ainda"])
def test_eval_refuses_an_out_folder_inside_the_repository(dataset_file, repo, capsys, where):
    target = repo / where if where else repo

    def forbidden(model):
        raise AssertionError("no client may be built")

    code = cli.main(eval_argv(dataset_file, target), client_factory=forbidden, repo_root=repo)

    assert code == 1
    assert "--out must be outside the repository" in capsys.readouterr().err
    assert sorted(path.name for path in repo.iterdir()) == []  # nada foi criado


def test_eval_accepts_an_out_folder_beside_the_repository(dataset_file, repo, tmp_path):
    client = FakeClient(question_replies("q01"))

    code = run_cli(eval_argv(dataset_file, tmp_path / "repo-saida", "--limit", "1"), client, repo)

    assert code == 0


def test_the_ceiling_returns_5_with_the_spent_value_before_any_call(
    dataset_file, out, repo, capsys
):
    assert (
        run_cli(
            eval_argv(dataset_file, out, "--question-id", "q01"),
            FakeClient(question_replies("q01")),
            repo,
        )
        == 0
    )
    capsys.readouterr()
    silent = FakeClient([])

    code = run_cli(
        eval_argv(dataset_file, out, "--limit", "2", ceiling="0.000000001"), silent, repo
    )

    assert code == 5
    assert silent.calls == []
    assert "cost ceiling reached: spent US$ 0.0" in capsys.readouterr().err
    assert not (out / "q02").exists()


def test_eval_resumes_a_complete_question_without_calling_the_llm(dataset_file, out, repo):
    argv = eval_argv(dataset_file, out, "--limit", "1")
    run_cli(argv, FakeClient(question_replies("q01")), repo)
    silent = FakeClient([])

    code = run_cli(argv, silent, repo)

    assert code == 0
    assert silent.calls == []


@pytest.mark.parametrize("ceiling", ["0", "-1", "nan", "inf"])
def test_a_ceiling_that_is_not_positive_returns_1(dataset_file, out, repo, capsys, ceiling):
    code = run_cli(eval_argv(dataset_file, out, ceiling=ceiling), FakeClient([]), repo)

    assert code == 1
    assert "--max-cost-usd must be a positive number" in capsys.readouterr().err


def test_a_ceiling_that_is_not_a_number_is_a_usage_error(dataset_file, out, repo, capsys):
    with pytest.raises(SystemExit) as exit_info:
        run_cli(eval_argv(dataset_file, out, ceiling="muito"), FakeClient([]), repo)

    assert exit_info.value.code == 2


@pytest.mark.parametrize("missing", ["--out", "--max-cost-usd"])
def test_the_out_folder_and_the_ceiling_are_required(dataset_file, out, repo, missing):
    argv = eval_argv(dataset_file, out)
    position = argv.index(missing)
    del argv[position : position + 2]

    with pytest.raises(SystemExit) as exit_info:
        run_cli(argv, FakeClient([]), repo)

    assert exit_info.value.code == 2


def test_the_dataset_is_required(out, repo):
    with pytest.raises(SystemExit) as exit_info:
        run_cli(["eval", "--out", str(out), "--max-cost-usd", "1"], FakeClient([]), repo)

    assert exit_info.value.code == 2


def test_a_missing_dataset_file_returns_1(tmp_path, out, repo, capsys):
    code = run_cli(eval_argv(tmp_path / "nao-existe.json", out), FakeClient([]), repo)

    assert code == 1
    assert "nao-existe.json" in capsys.readouterr().err
    assert not out.exists()


def test_an_invalid_dataset_returns_1_without_its_content(tmp_path, out, repo, capsys):
    path = tmp_path / "pequeno.json"
    path.write_text(json.dumps([record("q01")]), encoding="utf-8")  # faltam perguntas

    code = run_cli(eval_argv(path, out), FakeClient([]), repo)

    err = capsys.readouterr().err
    assert code == 1
    assert "1 knowledge-update questions without abstention" in err
    assert "swim" not in err
    assert not out.exists()


def test_an_unknown_question_id_and_a_bad_limit_return_1(dataset_file, out, repo, capsys):
    client = FakeClient([])

    assert run_cli(eval_argv(dataset_file, out, "--question-id", "q99"), client, repo) == 1
    assert "unknown question ids: q99" in capsys.readouterr().err
    assert run_cli(eval_argv(dataset_file, out, "--limit", "0"), client, repo) == 1
    assert "--limit must be at least 1" in capsys.readouterr().err
    assert client.calls == []


def test_question_id_reaches_a_question_outside_the_default_selection(dataset_file, out, repo):
    client = FakeClient(replies_for("q25"))

    code = run_cli(eval_argv(dataset_file, out, "--question-id", "q25"), client, repo)

    assert code == 0
    assert sorted(path.name for path in out.iterdir()) == ["q25", "summary.json"]


def test_question_id_loads_a_question_of_another_type_and_the_default_selection_does_not(
    dataset_file, out, repo, tmp_path
):
    client = FakeClient(replies_for("s01"))
    code = run_cli(eval_argv(dataset_file, out, "--question-id", "s01"), client, repo)
    assert code == 0
    assert sorted(path.name for path in out.iterdir()) == ["s01", "summary.json"]

    other = tmp_path / "padrao"
    default = [f"q{n:02d}" for n in range(1, 19)] + ["q19_abs", "q20_abs"]
    client = FakeClient(replies_for(*default))
    assert run_cli(eval_argv(dataset_file, other), client, repo) == 0
    assert sorted(path.name for path in other.iterdir()) == sorted([*default, "summary.json"])


def test_question_ids_can_be_repeated(dataset_file, out, repo):
    client = FakeClient(replies_for("q03", "q19_abs"))

    code = run_cli(
        eval_argv(dataset_file, out, "--question-id", "q03", "--question-id", "q19_abs"),
        client,
        repo,
    )

    assert code == 0
    assert sorted(path.name for path in out.iterdir()) == ["q03", "q19_abs", "summary.json"]


def test_an_llm_error_returns_1_with_the_question_id_and_no_summary(
    dataset_file, out, repo, capsys
):
    replies: list = replies_for("q01")
    replies[3] = LLMError("Anthropic API rate limit reached; try again later")

    code = run_cli(eval_argv(dataset_file, out, "--limit", "1"), FakeClient(replies), repo)

    assert code == 1
    assert "question q01: Anthropic API rate limit reached" in capsys.readouterr().err
    assert not (out / "summary.json").exists()


def test_an_out_path_that_is_a_file_returns_1(dataset_file, tmp_path, repo, capsys):
    target = tmp_path / "arquivo"
    target.write_text("x", encoding="utf-8")

    code = run_cli(eval_argv(dataset_file, target), FakeClient([]), repo)

    assert code == 1
    assert capsys.readouterr().err != ""


def test_eval_loads_the_key_from_the_dotenv_before_building_the_clients(dataset_file, out, repo):
    (repo / ".env").write_text(f"ANTHROPIC_API_KEY={KEY}\n", encoding="utf-8")
    seen = []
    shared = FakeClient(question_replies("q01"))

    def factory(model):
        seen.append(os.environ.get("ANTHROPIC_API_KEY"))
        return shared

    code = cli.main(
        eval_argv(dataset_file, out, "--limit", "1"), client_factory=factory, repo_root=repo
    )

    assert code == 0
    assert seen == [KEY] * 4


def test_an_unreadable_dotenv_returns_1_without_its_content(dataset_file, out, repo, capsys):
    (repo / ".env").write_bytes(b"\xff\xfeANTHROPIC_API_KEY=" + KEY.encode())

    code = run_cli(eval_argv(dataset_file, out), FakeClient([]), repo)

    err = capsys.readouterr().err
    assert code == 1
    assert "is not valid UTF-8" in err
    assert KEY not in err


def test_no_message_and_no_output_file_contains_the_value_of_the_key(
    dataset_file, tmp_path, repo, monkeypatch, capsys
):
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    out = tmp_path / "saida"
    argv = eval_argv(dataset_file, out, "--limit", "2")
    broken = replies_for("q01", "q02")
    broken[10] = LLMError("Anthropic API returned HTTP status 500")

    codes = [
        run_cli(eval_argv(dataset_file, repo / "dentro"), FakeClient([]), repo),  # recusado
        run_cli(argv, FakeClient(broken), repo),  # erro do LLM na q02
        run_cli(argv, FakeClient(question_replies("q02")), repo),  # retoma e termina
        run_cli(eval_argv(dataset_file, out, "--limit", "3", ceiling="1e-9"), FakeClient([]), repo),
        run_cli(eval_argv(tmp_path / "ausente.json", out), FakeClient([]), repo),
    ]

    assert codes == [1, 1, 0, 5, 1]
    captured = capsys.readouterr()
    assert KEY not in captured.out + captured.err
    files = [path for path in out.rglob("*") if path.is_file()]
    assert {path.name for path in files} >= {"memory.db", "result.json", "summary.json"}
    for path in files:
        assert KEY.encode() not in path.read_bytes(), path.name


def test_eval_appears_in_the_help_with_its_options(capsys):
    with pytest.raises(SystemExit):
        cli.main(["eval", "--help"])

    out = capsys.readouterr().out
    for fragment in (
        "DATASET",
        "--out",
        "--max-cost-usd",
        "--limit",
        "--question-id",
        "--answer-model",
        "--judge-model",
        "--haystack",
        "--distractors",
        "--full-sessions",
        "--sample-sessions",
    ):
        assert fragment in out


def haystack_file(tmp_path, question_id="q01", extra=2) -> Path:
    """`_s` da pergunta: as duas sessões de evidência e `extra` distratoras de uma fala."""
    ids = [f"{question_id}_old", f"{question_id}_new"] + [f"d{n}" for n in range(extra)]
    sessions = [[{"role": "user", "content": f"fact {n}"}] for n in range(len(ids))]
    path = tmp_path / "haystack_s.json"
    path.write_text(
        json.dumps(
            [
                {
                    "question_id": question_id,
                    "haystack_session_ids": ids,
                    "haystack_dates": ["2023/05/02 (Tue) 07:15"] * len(ids),
                    "haystack_sessions": sessions,
                    "answer_session_ids": ids[:2],
                }
            ]
        ),
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        (["--distractors", "2"], "--distractors needs --haystack"),
        (["--distractors", "-1"], "--distractors must be zero or a positive number"),
    ],
)
def test_distractors_without_haystack_or_negative_returns_1_without_calling_the_api(
    dataset_file, out, repo, capsys, extra, message
):
    client = FakeClient([])

    code = run_cli(eval_argv(dataset_file, out, "--limit", "1", *extra), client, repo)

    assert code == 1
    assert message in capsys.readouterr().err
    assert client.calls == []
    assert not out.exists()


def test_a_haystack_with_zero_distractors_returns_1_without_calling_the_api(
    dataset_file, out, repo, tmp_path, capsys
):
    client = FakeClient([])
    argv = eval_argv(dataset_file, out, "--limit", "1", "--haystack", str(haystack_file(tmp_path)))

    code = run_cli(argv, client, repo)

    assert code == 1
    assert "--haystack is only used with --distractors above zero" in capsys.readouterr().err
    assert client.calls == []


@pytest.mark.parametrize(
    ("distractors", "message"),
    [
        ("3", "has 2 candidate distractor sessions; 3 are needed"),
        ("1", "not found in the haystack file: q01"),
    ],
)
def test_a_haystack_without_the_question_or_enough_candidates_returns_1_without_the_api(
    dataset_file, out, repo, tmp_path, capsys, distractors, message
):
    client = FakeClient([])
    path = haystack_file(tmp_path, "q01" if distractors == "3" else "outra")
    argv = eval_argv(
        dataset_file, out, "--limit", "1", "--haystack", str(path), "--distractors", distractors
    )

    code = run_cli(argv, client, repo)

    assert code == 1
    assert message in capsys.readouterr().err
    assert client.calls == []
    assert not out.exists()


def test_distractors_are_ingested_and_the_summary_records_them(
    dataset_file, out, repo, tmp_path, capsys
):
    path = haystack_file(tmp_path, extra=1)
    base = question_replies("q01")
    # a distratora tem a data da `old` (entra depois dela): extrai `old`, `d0` e `new`; só a
    # `d0` e a `new` têm candidatas na consolidação
    replies = [
        base[0],
        {"memories": [{"title": "A fact.", "description": "A fact.", "excerpts": ["fact 2"]}]},
        {"links": []},
        base[1],
        {"links": [{"memory": "3", "related": ["1"]}]},
        {"decisions": [{"memory": "3", "outcome": "supersede", "target": "1"}]},
        *base[4:],
    ]
    client = FakeClient(replies)
    argv = eval_argv(
        dataset_file, out, "--limit", "1", "--haystack", str(path), "--distractors", "1"
    )

    code = run_cli(argv, client, repo)

    captured = capsys.readouterr()
    assert code == 0, captured.err
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["distractors"] == 1
    assert len(summary["haystack_sha256"]) == 64
    assert "Distractors per question: 1 (haystack SHA-256: " in captured.out


# --- M9.4: sessões inteiras e amostra de sessões -------------------------------------------


def with_answer_session_ids(dataset_file) -> None:
    records = json.loads(dataset_file.read_text(encoding="utf-8"))
    for item in records:
        item["answer_session_ids"] = item["haystack_session_ids"]
    dataset_file.write_text(json.dumps(records), encoding="utf-8")


def test_full_sessions_ingest_the_whole_session_and_the_result_records_the_option(
    dataset_file, out, repo
):
    with_answer_session_ids(dataset_file)
    client = FakeClient(replies_for("q01"))

    code = run_cli(eval_argv(dataset_file, out, "--limit", "1", "--full-sessions"), client, repo)

    assert code == 0
    assert "User: I swim 20 laps at the pool." in client.calls[0]["messages"][0]["content"]
    result = json.loads((out / "q01" / "result.json").read_text(encoding="utf-8"))
    assert result["full_sessions"] is True


def test_full_sessions_without_answer_session_ids_returns_1_without_calling_the_api(
    dataset_file, out, repo, capsys
):
    client = FakeClient([])

    code = run_cli(eval_argv(dataset_file, out, "--full-sessions"), client, repo)

    assert code == 1
    assert "lacks the keys: answer_session_ids" in capsys.readouterr().err
    assert client.calls == []


def test_sample_sessions_keeps_the_evidence_and_the_result_records_the_ids_and_the_size(
    tmp_path, dataset_file, out, repo
):
    records = json.loads(dataset_file.read_text(encoding="utf-8"))
    for item in records:
        item["answer_session_ids"] = item["haystack_session_ids"]
    dataset_file.write_text(json.dumps(records), encoding="utf-8")
    client = FakeClient(replies_for("q01"))

    code = run_cli(
        eval_argv(dataset_file, out, "--limit", "1", "--sample-sessions", "2"), client, repo
    )

    assert code == 0
    result = json.loads((out / "q01" / "result.json").read_text(encoding="utf-8"))
    assert result["sample_sessions"] == 2
    assert result["session_ids"] == ["q01_old", "q01_new"]


def test_sample_sessions_without_answer_session_ids_returns_1_without_calling_the_api(
    dataset_file, out, repo, capsys
):
    client = FakeClient([])

    code = run_cli(eval_argv(dataset_file, out, "--sample-sessions", "5"), client, repo)

    assert code == 1
    assert "lacks the keys: answer_session_ids" in capsys.readouterr().err
    assert client.calls == []


@pytest.mark.parametrize("value", ["0", "-3"])
def test_a_sample_that_is_not_a_positive_number_returns_1_without_calling_the_api(
    dataset_file, out, repo, capsys, value
):
    client = FakeClient([])

    code = run_cli(eval_argv(dataset_file, out, "--sample-sessions", value), client, repo)

    assert code == 1
    assert "--sample-sessions must be a positive whole number" in capsys.readouterr().err
    assert client.calls == []


def test_the_session_options_with_distractors_return_1_without_calling_the_api(
    tmp_path, dataset_file, out, repo, capsys
):
    with_answer_session_ids(dataset_file)
    client = FakeClient([])
    argv = eval_argv(
        dataset_file,
        out,
        "--full-sessions",
        "--haystack",
        str(haystack_file(tmp_path)),
        "--distractors",
        "2",
    )

    code = run_cli(argv, client, repo)

    assert code == 1
    assert "--distractors cannot be combined with" in capsys.readouterr().err
    assert client.calls == []


# --- M9.6: --conditions (D-E9-16) ----------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("agent,agent_checked,succession", "--conditions must be distinct and among"),
        ("agent,agent_checked,agent", "--conditions must be distinct and among"),
        ("agent_plain,flat_dated", "--conditions must include agent and agent_checked"),
    ],
)
def test_conditions_unknown_repeated_or_without_the_agent_return_1_without_calling_the_api(
    dataset_file, out, repo, capsys, value, message
):
    client = FakeClient([])

    code = run_cli(eval_argv(dataset_file, out, "--conditions", value), client, repo)

    assert code == 1
    assert message in capsys.readouterr().err
    assert client.calls == []


def test_conditions_with_an_empty_name_is_refused_by_the_parser(dataset_file, out, repo, capsys):
    with pytest.raises(SystemExit) as exit_info:
        run_cli(
            eval_argv(dataset_file, out, "--conditions", "agent,,flat_dated"), FakeClient([]), repo
        )

    assert exit_info.value.code == 2
    assert "--conditions has an empty name" in capsys.readouterr().err


def test_the_help_of_eval_and_of_the_cli_cite_conditions_search_heads_and_the_thresholds(capsys):
    for argv in (["eval", "--help"], ["serve", "--help"], ["--help"]):
        with pytest.raises(SystemExit):
            cli.main(argv)
    text = capsys.readouterr().out
    for term in ("--conditions", "compacted", "search_heads", "--sample-sessions 170", "150"):
        assert term in text


# --- M11.3: a condição `rag` ---------------------------------------------------------------

OPENROUTER_VAR = "OPENROUTER_API_KEY"
OPENROUTER_KEY = "sk-or-fake-key-must-not-appear"
RAG_CONDITIONS = "rag,agent,agent_checked,flat_dated"


@pytest.fixture
def rag_environment(monkeypatch):
    monkeypatch.delenv(OPENROUTER_VAR, raising=False)


def rag_dataset(tmp_path) -> Path:
    """Os mesmos registros, com `answer_session_ids` (que `--full-sessions` exige)."""
    ids = [f"q{n:02d}" for n in range(1, 19)] + ["q19_abs", "q20_abs"]
    records = []
    for question_id in ids:
        item = record(question_id)
        item["answer_session_ids"] = item["haystack_session_ids"]
        records.append(item)
    path = tmp_path / "dataset_rag.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


def rag_replies(question_id: str) -> list:
    selected = ("agent", "agent_checked", "flat_dated", "rag")  # a ordem de `ALL_CONDITIONS`
    labels = {
        "agent": "correct",
        "agent_checked": "correct",
        "flat_dated": "wrong",
        "rag": "correct",
    }
    letters = "abcd"
    judge = {
        f"label_{letters[i]}": labels[condition]
        for i, condition in enumerate(assignment(question_id, selected))
    }
    return [
        {"memories": [OLD]},
        {"memories": [NEW]},
        {"links": [{"memory": "2", "related": ["1"]}]},
        {"decisions": [{"memory": "2", "outcome": "supersede", "target": "1"}]},
        scripted_turn("40 laps."),  # `agent`, leitura
        scripted_turn("40 laps."),  # `agent_checked`, conferência
        {"answer": "20 laps."},  # flat_dated
        {"answer": "40 laps."},  # rag
        {**judge, "asks_for": "current"},
    ]


def test_rag_without_the_openrouter_key_is_refused_at_the_start_without_any_call(
    tmp_path, out, repo, capsys, rag_environment
):
    client = FakeClient(rag_replies("q01"))
    created: list = []

    code = cli.main(
        eval_argv(rag_dataset(tmp_path), out, "--conditions", RAG_CONDITIONS),
        client_factory=factory_of(client),
        repo_root=repo,  # sem `.env`
        embedder_factory=lambda key, cache: created.append((key, cache)),
    )

    error = capsys.readouterr().err
    assert code == 1
    assert "rag condition needs OPENROUTER_API_KEY" in error
    assert client.calls == [] and created == []  # nenhuma chamada, nenhum cliente de embeddings
    assert not out.exists()


def test_rag_runs_with_the_key_from_the_dotenv_and_the_key_stays_out_of_every_output(
    tmp_path, out, repo, capsys, rag_environment, fake_embedder, monkeypatch
):
    (repo / ".env").write_text(f"{OPENROUTER_VAR}={OPENROUTER_KEY}\n", encoding="utf-8")
    client = FakeClient(rag_replies("q01"))
    created: list = []
    embedder = fake_embedder(prompt_tokens=(200_000,))

    def make_embedder(key, cache):
        created.append((key, cache))
        return embedder

    argv = eval_argv(
        rag_dataset(tmp_path), out, "--question-id", "q01", "--full-sessions",
        "--conditions", RAG_CONDITIONS,
    )  # fmt: skip
    code = cli.main(
        argv, client_factory=factory_of(client), repo_root=repo, embedder_factory=make_embedder
    )

    captured = capsys.readouterr()
    assert code == 0
    assert created == [(OPENROUTER_KEY, out / "rag_cache")]  # a pasta do cache vai com o `--out`
    assert "Paired comparison with rag" in captured.out
    assert "Embeddings cost (rag, already in the total): US$ 0.0020" in captured.out
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["comparison"]["main"]["conditions"]["rag"]["correct"] == 0  # q01 é KU: à parte
    assert summary["comparison"]["seen"]["conditions"]["rag"]["correct"] == 1
    assert OPENROUTER_KEY not in captured.out + captured.err
    for path in (p for p in out.rglob("*") if p.is_file()):
        assert OPENROUTER_KEY.encode() not in path.read_bytes(), path.name


def test_the_default_conditions_do_not_include_rag_and_never_build_an_embeddings_client(
    dataset_file, out, repo, rag_environment
):
    args = cli.build_parser().parse_args(eval_argv(dataset_file, out))
    assert args.conditions == cli.CONDITIONS and "rag" not in args.conditions
    client = FakeClient(replies_for("q01"))

    def never(key, cache):
        raise AssertionError("the embeddings client is only for the rag condition")

    code = cli.main(
        eval_argv(dataset_file, out, "--limit", "1"),
        client_factory=factory_of(client),
        repo_root=repo,
        embedder_factory=never,
    )

    assert code == 0


def test_rag_without_the_optional_extra_says_how_to_install_it_before_any_call(
    tmp_path, out, repo, capsys, rag_environment, monkeypatch
):
    monkeypatch.setenv(OPENROUTER_VAR, OPENROUTER_KEY)
    monkeypatch.delitem(sys.modules, "llm_memory.evaluation.embeddings")
    monkeypatch.setitem(sys.modules, "numpy", None)
    client = FakeClient(rag_replies("q01"))

    code = run_cli(
        eval_argv(rag_dataset(tmp_path), out, "--conditions", RAG_CONDITIONS), client, repo
    )

    assert code == 1
    assert "uv sync --extra rag" in capsys.readouterr().err
    assert client.calls == []


def test_the_default_embeddings_client_gets_the_key_the_cache_folder_and_two_requests(tmp_path):
    embedder = cli._default_embedder(OPENROUTER_KEY, tmp_path / "rag_cache")

    assert embedder.cache_dir == tmp_path / "rag_cache"
    assert embedder.concurrency == 2
    assert OPENROUTER_KEY not in repr(embedder)


def test_the_help_of_eval_documents_the_rag_condition_its_key_cache_and_the_round_command(capsys):
    with pytest.raises(SystemExit):
        cli.main(["eval", "--help"])

    text = " ".join(capsys.readouterr().out.split())
    for term in (
        "rag is the classic retrieval",
        "raw_truncated, rag (default",  # `rag` é uma das condições possíveis de `--conditions`
        "OPENROUTER_API_KEY",
        "uv sync --extra rag",
        "<--out>/rag_cache",
        "refused before any paid call",
        "--conditions rag,agent,agent_checked,flat_dated",
        "--full-sessions --sample-sessions 170",
    ):
        assert term in text
