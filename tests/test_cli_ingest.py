"""`llm-memory ingest` (PRD E2, §5.8, M2.4.1): FakeClient injetado, rede bloqueada."""

import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from llm_memory import cli
from llm_memory.llm import FakeClient, LLMError, LLMReply
from llm_memory.storage import Layout, Store

pytestmark = pytest.mark.usefixtures("block_network")

HOME_VAR = "LLM_MEMORY_HOME"
TEXT = "Ana decidiu se mudar para Santos.\nBia continua em Recife, apesar do frio."
GOOD_1 = ("Ana moved to Santos.", ["decidiu se mudar para Santos"])
GOOD_2 = ("Bia lives in Recife.", ["Bia continua em Recife"])
BAD = ("Ana moved to Santos.", ["Ana resolveu ir para Santos"])
KEY = "sk-ant-fake-key-must-not-appear"


@pytest.fixture
def valid_home(tmp_path, monkeypatch) -> Path:
    home = tmp_path / "dados"
    monkeypatch.setenv(HOME_VAR, str(home))
    return home


@pytest.fixture
def initialized_home(valid_home) -> Path:
    Store.open(Layout(valid_home)).close()
    return valid_home


def reply(*memories):
    return {
        "memories": [{"title": t, "description": "d", "excerpts": list(e)} for t, e in memories]
    }


def factory_of(client, consolidation=None):
    """O `ingest` cria dois clientes, nesta ordem: o da extração e o da `consolidation`.

    Sem roteiro para a `consolidation`, qualquer chamada dela falha (o 1.º `event` não tem par).
    """
    clients = iter([client, consolidation or FakeClient([])])
    return lambda model: next(clients)


@pytest.fixture
def text_file(tmp_path) -> Path:
    path = tmp_path / "conversa.txt"
    path.write_text(TEXT, encoding="utf-8")
    return path


def counts(home):
    with Store.open(Layout(home)) as store:
        conn = store.db.conn
        return tuple(
            conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("events", "heads", "memories", "triggers")
        )


def test_ingest_saves_and_prints_the_event_and_memory_ids(valid_home, text_file, capsys):
    client = FakeClient([reply(GOOD_1, GOOD_2)])

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == (
        "ingested event 1: memories 1, 2\n"
        "consolidated 2 memories: merge 0, supersede 0, branch 0, late_event 0, new_root 2\n"
    )
    assert captured.err == ""
    assert counts(valid_home) == (1, 2, 0, 2)


def test_ingest_passes_source_and_occurred_at_and_the_configured_model(
    valid_home, text_file, monkeypatch
):
    monkeypatch.setenv("LLM_MEMORY_EXTRACTION_MODEL", "modelo-x")
    models = []

    def factory(model):
        models.append(model)
        return FakeClient([reply(GOOD_1)])

    code = cli.main(
        ["ingest", str(text_file), "--source", "chat", "--occurred-at", "2026-01-02"],
        client_factory=factory,
    )

    assert code == 0
    # extração com o modelo dela; o 2.º cliente, o da `consolidation` (padrão da configuração)
    assert models == ["modelo-x", "claude-sonnet-5-5"]
    with Store.open(Layout(valid_home)) as store:
        row = store.db.conn.execute("SELECT occurred_at, source FROM events").fetchone()
    assert tuple(row) == ("2026-01-02", "chat")


def test_ingest_reads_standard_input_as_bytes(valid_home, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(TEXT.encode("utf-8"))))
    client = FakeClient([reply(GOOD_1)])

    code = cli.main(["ingest", "-"], client_factory=factory_of(client))

    assert code == 0
    assert capsys.readouterr().out.startswith("ingested event 1: memories 1\n")
    assert TEXT in client.calls[0]["messages"][0]["content"]


def test_ingest_from_standard_input_with_invalid_utf8_returns_1(valid_home, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"\xff\xfe\xfa texto")))
    client = FakeClient([])

    code = cli.main(["ingest", "-"], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 1
    assert "UTF-8" in captured.err
    assert captured.out == ""
    assert client.calls == []


def test_ingest_without_a_valid_memory_returns_4_and_saves_nothing(valid_home, text_file, capsys):
    client = FakeClient([reply(BAD), reply(BAD), reply(BAD)])

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 4
    assert captured.out == ""
    assert "no valid memory was extracted; nothing was saved" in captured.err
    assert "Ana resolveu" not in captured.err
    assert counts(valid_home) == (0, 0, 0, 0)


def test_ingest_with_a_missing_file_returns_1_without_creating_the_data_folder(
    valid_home, tmp_path, capsys
):
    client = FakeClient([])

    code = cli.main(["ingest", str(tmp_path / "nao-existe.txt")], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 1
    assert "could not read" in captured.err
    assert captured.out == ""
    assert not valid_home.exists()
    assert client.calls == []


def test_ingest_with_a_directory_as_file_returns_1(valid_home, tmp_path, capsys):
    code = cli.main(["ingest", str(tmp_path)], client_factory=factory_of(FakeClient([])))

    assert code == 1
    assert "could not read" in capsys.readouterr().err


def test_ingest_with_invalid_utf8_in_the_file_returns_1(valid_home, tmp_path, capsys):
    path = tmp_path / "ruim.txt"
    path.write_bytes(b"\xff\xfe\xfa texto")
    client = FakeClient([])

    code = cli.main(["ingest", str(path)], client_factory=factory_of(client))

    assert code == 1
    assert "UTF-8" in capsys.readouterr().err
    assert client.calls == []


def test_ingest_with_an_invalid_occurred_at_returns_1_before_calling_the_llm(
    valid_home, text_file, capsys
):
    client = FakeClient([])

    code = cli.main(
        ["ingest", str(text_file), "--occurred-at", "ontem"], client_factory=factory_of(client)
    )

    captured = capsys.readouterr()
    assert code == 1
    assert "occurred_at" in captured.err
    assert captured.out == ""
    assert client.calls == []
    assert counts(valid_home) == (0, 0, 0, 0)


def test_ingest_with_an_invalid_configuration_returns_1(monkeypatch, text_file, capsys):
    monkeypatch.delenv(HOME_VAR, raising=False)

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(FakeClient([])))

    captured = capsys.readouterr()
    assert code == 1
    assert HOME_VAR in captured.err


def test_ingest_with_an_llm_error_returns_1_and_saves_nothing(valid_home, text_file, capsys):
    client = FakeClient([LLMError("Anthropic API rate limit reached; try again later")])

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 1
    assert captured.err == "Anthropic API rate limit reached; try again later\n"
    assert captured.out == ""
    assert counts(valid_home) == (0, 0, 0, 0)


def test_ingest_warns_on_stderr_about_repeated_titles_and_discards(valid_home, text_file, capsys):
    first = FakeClient([reply(GOOD_1, GOOD_2)])
    assert cli.main(["ingest", str(text_file)], client_factory=factory_of(first)) == 0
    capsys.readouterr()
    script = [reply(GOOD_2, GOOD_1, BAD)] * 3
    second = FakeClient(script)
    unrelated = FakeClient(
        [{"links": [{"memory": "3", "related": []}, {"memory": "4", "related": []}]}]
    )

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(second, unrelated))

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == (
        "ingested event 2: memories 3, 4\n"
        "consolidated 2 memories: merge 0, supersede 0, branch 0, late_event 0, new_root 2\n"
    )
    assert captured.err.splitlines() == [
        "memory 3 has the same title as head(s) 2",
        "memory 4 has the same title as head(s) 1",
        "discarded 1 memory: excerpts not literal",
    ]


def test_ingest_uses_the_plural_when_several_memories_are_discarded(valid_home, text_file, capsys):
    bad_2 = ("Bia lives in Recife.", ["Bia mora em Recife"])
    script = [reply(GOOD_1, BAD, bad_2)] * 3

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(FakeClient(script)))

    assert code == 0
    assert capsys.readouterr().err.startswith("discarded 2 memories: ")


def test_ingest_messages_never_carry_the_event_text_or_the_key(
    valid_home, text_file, monkeypatch, capsys
):
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    cli.main(["ingest", str(text_file)], client_factory=factory_of(FakeClient([reply(BAD)] * 3)))
    cli.main(
        ["ingest", str(text_file), "--occurred-at", "ontem"],
        client_factory=factory_of(FakeClient([])),
    )

    captured = capsys.readouterr()
    for fragment in ("Santos", "Recife", KEY):
        assert fragment not in captured.out + captured.err


def test_the_default_client_is_not_built_when_a_factory_is_injected(
    valid_home, text_file, monkeypatch
):
    def forbidden(model):
        raise AssertionError("AnthropicClient must not be built")

    monkeypatch.setattr(cli, "AnthropicClient", forbidden)

    assert (
        cli.main(["ingest", str(text_file)], client_factory=factory_of(FakeClient([reply(GOOD_1)])))
        == 0
    )


def test_ingest_help_no_longer_says_not_implemented(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["ingest", "--help"])

    out = capsys.readouterr().out
    assert exit_info.value.code == 0
    assert "not implemented" not in out
    for fragment in ("FILE", "--source", "--occurred-at"):
        assert fragment in out


def test_ingest_without_file_is_a_usage_error(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["ingest"])

    assert exit_info.value.code == 2


# --- `.env`: só o `ingest` o lê (D-E2-3) -----------------------------------------------------


@pytest.fixture
def fake_root(tmp_path, monkeypatch) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    (root / ".env").write_text(f"ANTHROPIC_API_KEY={KEY}\n", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")  # registra a restauração do ambiente
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    return root


def test_ingest_loads_the_key_from_the_dotenv_before_building_the_client(
    valid_home, text_file, fake_root
):
    seen = []

    def factory(model):
        seen.append(os.environ.get("ANTHROPIC_API_KEY"))
        return FakeClient([reply(GOOD_1)])

    code = cli.main(["ingest", str(text_file)], client_factory=factory, repo_root=fake_root)

    assert code == 0
    assert seen == [KEY, KEY]  # os dois clientes, antes de qualquer gravação


def test_check_does_not_read_the_dotenv(initialized_home, fake_root, capsys):
    code = cli.main(["check"], repo_root=fake_root)

    assert code == 0
    assert "ANTHROPIC_API_KEY" not in os.environ


def test_an_unreadable_dotenv_is_a_config_error_without_its_content(
    valid_home, text_file, tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    root.mkdir()
    (root / ".env").write_bytes(b"\xff\xfe ANTHROPIC_API_KEY=segredo")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.delenv("ANTHROPIC_API_KEY")

    code = cli.main(
        ["ingest", str(text_file)], client_factory=factory_of(FakeClient([])), repo_root=root
    )

    captured = capsys.readouterr()
    assert code == 1
    assert "not valid UTF-8" in captured.err
    assert "segredo" not in captured.err


# --- Critério de saída da E2: os 20 `event`s da M2.1 --------------------------------------------

DATA = Path(__file__).parent / "ingestion" / "data" / "events_m21.json"


class UnrelatedClient:
    """Cliente da `consolidation` que não relaciona nada (chamada 1 vazia): tudo vira `new_root`."""

    def complete_json(self, *, system, messages, schema):
        ids = schema["properties"]["links"]["items"]["properties"]["memory"]["enum"]
        return LLMReply({"links": [{"memory": i, "related": []} for i in ids]}, 0, 0)


def test_the_twenty_m21_events_become_consolidated_heads_and_check_is_clean(
    valid_home, tmp_path, capsys
):
    events = json.loads(DATA.read_text(encoding="utf-8"))
    assert len(events) == 20
    for number, event in enumerate(events, start=1):
        path = tmp_path / f"{event['name']}.txt"
        path.write_bytes(event["text"].encode("utf-8"))
        # o arquivo guarda respostas da M2.1, anteriores à `description` (D-E8-2)
        memories = [{**memory, "description": "d"} for memory in event["memories"]]
        client = FakeClient([{"memories": memories}])

        code = cli.main(["ingest", str(path)], client_factory=factory_of(client, UnrelatedClient()))

        out = capsys.readouterr().out
        assert code == 0, event["name"]
        assert out.startswith(f"ingested event {number}: memories "), event["name"]

    with Store.open(Layout(valid_home)) as store:
        heads = store.heads_list()
        assert len(heads) >= 20
        for head_id, _ in heads:
            assert store.get_head(head_id).consolidated is True
            assert store.get_decision(head_id).linked_by == "ingestion"
            triggers = store.triggers_of(head_id)
            assert triggers
            texts = {e[0]: e[1] for e in store.db.conn.execute("SELECT id, text FROM events")}
            for trigger in triggers:
                assert trigger.excerpts
                assert all(x in texts[trigger.event_id] for x in trigger.excerpts)
    assert cli.main(["check"]) == 0
    assert capsys.readouterr().out == "check: no problems found\n"


# --- Saída em UTF-8 com redirecionamento ------------------------------------------------------


@pytest.mark.slow
def test_ingest_output_is_utf8_when_redirected(tmp_path):
    # `-m llm_memory` real: sem credencial o SDK falha; o caminho UTF-8 é o do nome do arquivo.
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in {"PYTHONUTF8", "PYTHONIOENCODING"}
    }
    env[HOME_VAR] = str(tmp_path / "dados")
    result = subprocess.run(
        [sys.executable, "-m", "llm_memory", "ingest", str(tmp_path / "memória.txt")],
        capture_output=True,
        env=env,
        check=False,
    )

    assert result.returncode == 1
    assert "memória.txt" in result.stderr.decode("utf-8")


def test_ingest_with_a_data_path_that_is_a_file_returns_1(valid_home, text_file, capsys):
    valid_home.write_text("não é pasta", encoding="utf-8")
    client = FakeClient([reply(GOOD_1)])

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(client))

    assert code == 1
    assert capsys.readouterr().out == ""
    assert client.calls == []


@pytest.mark.parametrize(
    "extra, content",
    [
        ([], b"   \n"),
        ([], ("a" * 200_001).encode("utf-8")),
        (["--occurred-at", "ontem"], TEXT.encode("utf-8")),
        (["--source", "linha1\nlinha2"], TEXT.encode("utf-8")),
    ],
    ids=["empty", "too-long", "bad-occurred-at", "source-with-newline"],
)
def test_invalid_input_returns_1_and_creates_neither_folder_nor_database(
    extra, content, valid_home, tmp_path, capsys
):
    path = tmp_path / "entrada.txt"
    path.write_bytes(content)
    client = FakeClient([])

    code = cli.main(["ingest", str(path), *extra], client_factory=factory_of(client))

    assert code == 1
    assert capsys.readouterr().out == ""
    assert not valid_home.exists()
    assert client.calls == []
