"""`llm-memory consolidate` e a `consolidation` do `ingest` (PRD E3, §5.7, M3.4.1–M3.4.2).

`FakeClient` injetado, rede bloqueada. Os roteiros da `consolidation` são a chamada 1 (relacionados
por Nᵢ) e, havendo relacionados, a chamada 2 (decisões).
"""

import os
from pathlib import Path

import pytest

from llm_memory import cli
from llm_memory.llm import NO_CREDENTIALS, FakeClient, LLMError
from llm_memory.storage import Layout, Store

pytestmark = pytest.mark.usefixtures("block_network")

HOME_VAR = "LLM_MEMORY_HOME"
RECEIVED = "2026-12-13T00:00:00Z"
OLD = ("Ana lives in Rio.", ["Ana mora no Rio"])
NEW = ("Ana lives in Santos.", ["Ana mora em Santos"])
TEXT = "Ana mora em Santos agora."
LINK_2_TO_1 = {"links": [{"memory": "2", "related": ["1"]}]}
SUPERSEDE = {"decisions": [{"memory": "2", "outcome": "supersede", "target": "1"}]}
NO_TARGET = {"decisions": [{"memory": "2", "outcome": "supersede", "target": ""}]}
ROOTS = "merge 0, supersede 0, branch 0, late_event 0, new_root"
SECRETS = (
    "Ana lives in Rio.",
    "Ana lives in Santos.",
    "Ana mora no Rio",
    "Ana mora em Santos",
)  # nenhuma saída traz `title`, `excerpt` nem texto de `event`


@pytest.fixture
def home(tmp_path, monkeypatch) -> Path:
    for variable in ("LLM_MEMORY_EXTRACTION_MODEL", "LLM_MEMORY_CONSOLIDATION_MODEL"):
        monkeypatch.delenv(variable, raising=False)
    path = tmp_path / "dados"
    monkeypatch.setenv(HOME_VAR, str(path))
    return path


def seed(home: Path, *memories: tuple[str, list[str]], root: bool = False) -> None:
    """Um `event` com as `memory` dadas, `pending` (ou `new_root` se `root`)."""
    text = ". ".join(excerpt for _, excerpts in memories for excerpt in excerpts)
    with Store.open(Layout(home)) as store:
        _, ids = store.add_event_with_heads(
            text, None, None, RECEIVED, [(t, "d", e, False) for t, e in memories]
        )
        if root:
            for memory_id in ids:
                store.record_new_root(
                    memory_id, linked_by="ingestion", model="m", decided_at=RECEIVED
                )


def pending_ids(home: Path) -> list[int]:
    with Store.open(Layout(home)) as store:
        return [
            head_id for event in store.pending_events() for head_id in store.pending_heads_of(event)
        ]


def decisions(home: Path) -> list[tuple[int, str, int | None, str, str]]:
    with Store.open(Layout(home)) as store:
        rows = store.db.conn.execute(
            "SELECT memory_id, outcome, target_id, linked_by, model FROM decisions ORDER BY id"
        )
        return [tuple(row) for row in rows]


def event_count(home: Path) -> int:
    with Store.open(Layout(home)) as store:
        return store.db.conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]


def factory_of(*clients):
    """Os clientes na ordem em que a CLI os cria."""
    remaining = iter(clients)
    return lambda model: next(remaining)


def assert_no_text(captured) -> None:
    for secret in SECRETS:
        assert secret not in captured.out + captured.err


@pytest.fixture
def text_file(tmp_path) -> Path:
    path = tmp_path / "conversa.txt"
    path.write_text(TEXT, encoding="utf-8")
    return path


def extraction(*memories) -> FakeClient:
    return FakeClient(
        [{"memories": [{"title": t, "description": t, "excerpts": e} for t, e in memories]}]
    )


# ------------------------------------------------------------------------ `consolidate`


def test_consolidate_decides_the_pending_memories_and_exits_0(home, capsys):
    seed(home, OLD, root=True)
    seed(home, NEW)
    client = FakeClient([LINK_2_TO_1, SUPERSEDE])

    code = cli.main(["consolidate"], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == (
        "consolidated 1 memory: merge 0, supersede 1, branch 0, late_event 0, new_root 0\n"
    )
    assert captured.err == ""
    assert pending_ids(home) == []
    assert_no_text(captured)


def test_consolidate_records_linked_by_periodic_and_the_consolidation_model(
    home, monkeypatch, capsys
):
    monkeypatch.setenv("LLM_MEMORY_CONSOLIDATION_MODEL", "modelo-c")
    seed(home, OLD, root=True)
    seed(home, NEW)
    models = []

    def factory(model):
        models.append(model)
        return FakeClient([LINK_2_TO_1, SUPERSEDE])

    assert cli.main(["consolidate"], client_factory=factory) == 0

    assert models == ["modelo-c"]
    assert decisions(home) == [
        (1, "new_root", None, "ingestion", "m"),
        (2, "supersede", 1, "periodic", "modelo-c"),
    ]


def test_consolidate_with_nothing_pending_exits_0_without_calling_the_llm(home, capsys):
    seed(home, OLD, root=True)

    code = cli.main(["consolidate"], client_factory=factory_of(FakeClient([])))

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == f"consolidated 0 memories: {ROOTS} 0\n"
    assert captured.err == ""


def test_consolidate_opens_the_store_like_ingest_and_creates_the_empty_database(home, capsys):
    code = cli.main(["consolidate"], client_factory=factory_of(FakeClient([])))

    assert code == 0
    assert (home / "memory.db").is_file()


def test_consolidate_exits_6_on_a_refusal_and_names_the_memory_and_the_rule(home, capsys):
    seed(home, OLD, root=True)
    seed(home, NEW)
    client = FakeClient([LINK_2_TO_1, NO_TARGET])

    code = cli.main(["consolidate"], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 6
    assert captured.out == f"consolidated 0 memories: {ROOTS} 0\n"
    assert captured.err.splitlines() == [
        "memory 2: rule 3: supersede without a target",
        "1 memory left pending",
    ]
    assert pending_ids(home) == [2]  # sem `decision`, e o `event` não é desfeito
    assert_no_text(captured)


def test_consolidate_exits_6_on_an_llm_error_and_names_the_event(home, capsys):
    seed(home, OLD, root=True)
    seed(home, NEW)
    client = FakeClient([LLMError("Anthropic API returned HTTP status 529")])

    code = cli.main(["consolidate"], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 6
    assert captured.out == f"consolidated 0 memories: {ROOTS} 0\n"
    assert captured.err.splitlines() == [
        "consolidation stopped at event 2: Anthropic API returned HTTP status 529",
        "1 memory left pending",
    ]
    assert pending_ids(home) == [2]
    assert_no_text(captured)


def test_consolidate_without_credentials_exits_1_with_the_same_stderr_lines(home, capsys):
    seed(home, OLD, root=True)
    seed(home, NEW)
    client = FakeClient([LLMError(NO_CREDENTIALS)])

    code = cli.main(["consolidate"], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 1
    assert captured.err.splitlines() == [
        f"consolidation stopped at event 2: {NO_CREDENTIALS}",
        "1 memory left pending",
    ]
    assert pending_ids(home) == [2]


def test_consolidate_stops_at_the_first_failing_event_and_counts_every_pending_memory(home, capsys):
    seed(home, OLD, root=True)
    seed(home, NEW, ("Ana has a cat.", ["Ana tem um gato"]))
    seed(home, ("Ana has a dog.", ["Ana tem um cão"]))
    client = FakeClient([LLMError("boom")])

    code = cli.main(["consolidate"], client_factory=factory_of(client))

    captured = capsys.readouterr()
    assert code == 6
    assert captured.err.splitlines()[-1] == "3 memories left pending"
    assert len(client.calls) == 1  # o 3.º `event` não é tratado: a ordem é preservada


def test_consolidate_with_an_unreadable_dotenv_exits_1_without_its_content(
    home, tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    root.mkdir()
    (root / ".env").write_bytes(b"\xff\xfe ANTHROPIC_API_KEY=segredo")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.delenv("ANTHROPIC_API_KEY")

    code = cli.main(["consolidate"], client_factory=factory_of(FakeClient([])), repo_root=root)

    captured = capsys.readouterr()
    assert code == 1
    assert "segredo" not in captured.err
    assert captured.out == ""


def test_consolidate_with_an_invalid_model_variable_exits_1(home, monkeypatch, capsys):
    monkeypatch.setenv("LLM_MEMORY_CONSOLIDATION_MODEL", "dois nomes")

    code = cli.main(["consolidate"], client_factory=factory_of(FakeClient([])))

    assert code == 1
    assert "LLM_MEMORY_CONSOLIDATION_MODEL" in capsys.readouterr().err


def test_consolidate_loads_the_key_from_the_dotenv_before_building_the_client(
    home, tmp_path, monkeypatch
):
    root = tmp_path / "repo"
    root.mkdir()
    (root / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-fake\n", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    seen = []

    def factory(model):
        seen.append(os.environ.get("ANTHROPIC_API_KEY"))
        return FakeClient([])

    assert cli.main(["consolidate"], client_factory=factory, repo_root=root) == 0
    assert seen == ["sk-ant-fake"]


def test_consolidate_help_no_longer_says_not_implemented(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["consolidate", "--help"])

    assert exit_info.value.code == 0
    assert "not implemented" not in capsys.readouterr().out


# --------------------------------------------------------------------- `ingest` consolida


def test_ingest_consolidates_right_after_saving_with_linked_by_ingestion(
    home, text_file, monkeypatch, capsys
):
    monkeypatch.setenv("LLM_MEMORY_CONSOLIDATION_MODEL", "modelo-c")
    seed(home, OLD, root=True)
    models = []
    clients = iter([extraction(NEW), FakeClient([LINK_2_TO_1, SUPERSEDE])])

    def factory(model):
        models.append(model)
        return next(clients)

    code = cli.main(["ingest", str(text_file)], client_factory=factory)

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == (
        "ingested event 2: memories 2\n"
        "consolidated 1 memory: merge 0, supersede 1, branch 0, late_event 0, new_root 0\n"
    )
    assert captured.err == ""
    assert models == ["claude-haiku-5-5", "modelo-c"]  # 2.º cliente: o modelo da `consolidation`
    assert decisions(home)[-1] == (2, "supersede", 1, "ingestion", "modelo-c")
    assert pending_ids(home) == []
    assert_no_text(captured)


def test_ingest_exits_6_keeping_the_event_and_heads_when_the_consolidation_is_refused(
    home, text_file, capsys
):
    seed(home, OLD, root=True)
    clients = factory_of(extraction(NEW), FakeClient([LINK_2_TO_1, NO_TARGET]))

    code = cli.main(["ingest", str(text_file)], client_factory=clients)

    captured = capsys.readouterr()
    assert code == 6
    assert captured.out == (f"ingested event 2: memories 2\nconsolidated 0 memories: {ROOTS} 0\n")
    assert captured.err.splitlines() == [
        "memory 2: rule 3: supersede without a target",
        "1 memory left pending",
    ]
    assert event_count(home) == 2
    assert pending_ids(home) == [2]
    assert_no_text(captured)


def test_ingest_exits_6_keeping_the_event_and_heads_when_the_consolidation_llm_fails(
    home, text_file, capsys
):
    seed(home, OLD, root=True)
    failing = FakeClient([LLMError("Anthropic API returned HTTP status 500")])

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(extraction(NEW), failing))

    captured = capsys.readouterr()
    assert code == 6
    assert captured.out.startswith("ingested event 2: memories 2\n")
    assert captured.err.splitlines() == [
        "consolidation stopped at event 2: Anthropic API returned HTTP status 500",
        "1 memory left pending",
    ]
    assert event_count(home) == 2
    assert pending_ids(home) == [2]
    assert_no_text(captured)


def test_ingest_without_credentials_in_the_consolidation_exits_1_keeping_the_event(
    home, text_file, capsys
):
    seed(home, OLD, root=True)
    failing = FakeClient([LLMError(NO_CREDENTIALS)])

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(extraction(NEW), failing))

    captured = capsys.readouterr()
    assert code == 1
    assert captured.out.startswith("ingested event 2: memories 2\n")
    assert captured.err.splitlines()[0] == f"consolidation stopped at event 2: {NO_CREDENTIALS}"
    assert event_count(home) == 2
    assert pending_ids(home) == [2]


def test_the_next_consolidate_decides_what_the_ingest_left_pending_as_periodic(
    home, text_file, capsys
):
    seed(home, OLD, root=True)
    failing = FakeClient([LLMError("boom")])
    cli.main(["ingest", str(text_file)], client_factory=factory_of(extraction(NEW), failing))
    capsys.readouterr()

    code = cli.main(
        ["consolidate"], client_factory=factory_of(FakeClient([LINK_2_TO_1, SUPERSEDE]))
    )

    assert code == 0
    assert pending_ids(home) == []
    assert [d[3] for d in decisions(home)] == ["ingestion", "periodic"]


def test_ingest_extraction_failure_still_exits_1_and_never_creates_the_second_client_call(
    home, text_file, capsys
):
    failing = FakeClient([LLMError("Anthropic API returned HTTP status 500")])
    consolidation = FakeClient([])

    code = cli.main(["ingest", str(text_file)], client_factory=factory_of(failing, consolidation))

    assert code == 1
    assert consolidation.calls == []
