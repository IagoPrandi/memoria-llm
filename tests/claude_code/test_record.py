"""Gravação e recuperação (PRD E10, M10.3.1 e M10.3.3): `FakeClient`, transcrições sintéticas."""

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from transcripts import PHRASE, REPLY, conversation, row, write_rows

from llm_memory.claude_code import registry
from llm_memory.claude_code.record import RecordOutcome, record_transcript, recover
from llm_memory.config import Config
from llm_memory.llm import FakeClient, LLMError
from llm_memory.storage import Layout, Store

HERE = Path(__file__).parent
RIO = {
    "memories": [
        {
            "title": "Ana lives in Rio.",
            "description": "Ana lives in Rio.",
            "excerpts": ["Ana mora no Rio"],
        }
    ]
}
BAD = {
    "memories": [{"title": "Ana moved.", "description": "x", "excerpts": ["frase que não existe"]}]
}
SUPERSEDE = [
    {"links": [{"memory": "2", "related": ["1"]}]},
    {"decisions": [{"memory": "2", "outcome": "supersede", "target": "1"}]},
]


@pytest.fixture
def config(tmp_path) -> Config:
    return Config(home=tmp_path / "dados")


@pytest.fixture
def transcript(tmp_path) -> Path:
    return tmp_path / "projetos" / "proj" / "sessao.jsonl"


def factory(*clients):
    """O gravador cria dois clientes, nesta ordem: o da extração e o da `consolidation`."""
    pending = iter(clients)
    return lambda model: next(pending)


def no_api(model):
    raise AssertionError("the API must not be called")


def sources(config):
    with Store.open(Layout(config.home)) as store:
        return store.db.conn.execute(
            "SELECT source, occurred_at FROM events ORDER BY id"
        ).fetchall()


def lines(config, result=None):
    return [r for r in registry.read(config.home) if result in (None, r["result"])]


def test_segunda_gravacao_sem_turno_novo_nao_chama_a_api_nem_cria_event(config, transcript):
    conversation(transcript, [PHRASE, "Entendi."])
    first = record_transcript(
        config,
        transcript,
        event="session-end",
        client_factory=factory(FakeClient([REPLY]), FakeClient([])),
    )
    second = record_transcript(config, transcript, event="session-end", client_factory=no_api)
    assert (first.result, first.events, first.memories) == ("recorded", 1, 1)
    assert second == RecordOutcome("nothing_new")
    assert sources(config) == [("claude-code:sessao:2", "2026-12-11T10:00:00.000Z")]
    assert [r["result"] for r in lines(config)] == ["recorded", "nothing_new"]


def test_so_os_turnos_depois_da_posicao_vao_ao_event(config, transcript):
    conversation(transcript, ["Ana mora no Rio", "Entendi."])
    record_transcript(
        config,
        transcript,
        event="pre-compact",
        client_factory=factory(FakeClient([RIO]), FakeClient([])),
    )
    conversation(transcript, ["Ana mora no Rio", "Entendi.", PHRASE, "Anotado."])
    extraction = FakeClient([REPLY])
    record_transcript(
        config,
        transcript,
        event="session-end",
        client_factory=factory(extraction, FakeClient(SUPERSEDE)),
    )
    (call,) = extraction.calls
    assert PHRASE in call["messages"][0]["content"]
    assert "Rio" not in call["messages"][0]["content"]
    assert [s for s, _ in sources(config)] == ["claude-code:sessao:2", "claude-code:sessao:4"]
    assert sources(config)[1][1] == "2026-12-11T10:02:00.000Z"  # `occurred_at` do 1.º turno novo


def test_trecho_sem_memory_valida_deixa_a_posicao_no_registro(config, transcript):
    conversation(transcript, [PHRASE, "Entendi."])
    first = record_transcript(
        config,
        transcript,
        event="session-end",
        client_factory=factory(FakeClient([BAD] * 3), FakeClient([])),
    )
    second = record_transcript(config, transcript, event="session-end", client_factory=no_api)
    assert first.result == "no_memory"
    assert second.result == "nothing_new"
    assert [(r["result"], r.get("last_line")) for r in lines(config)] == [
        ("no_memory", 2),
        ("nothing_new", None),
    ]
    assert sources(config) == []


def test_trava_segura_o_segundo_gravador_ate_o_primeiro_terminar(config, transcript):
    conversation(transcript, [PHRASE, "Entendi."])

    class Blocking:
        entered, release = threading.Event(), threading.Event()
        inner = FakeClient([REPLY])

        def complete_json(self, **kwargs):
            self.entered.set()
            assert self.release.wait(10)
            return self.inner.complete_json(**kwargs)

    first_client = Blocking()
    outcomes = {}

    def run(name, client):
        try:
            outcomes[name] = record_transcript(
                config, transcript, event="record", client_factory=factory(client, FakeClient([]))
            )
        except BaseException as error:  # sem a trava, o 2.º chama a extração e quebra aqui
            outcomes[name] = error

    first = threading.Thread(target=run, args=("first", first_client))
    first.start()
    assert first_client.entered.wait(10)
    second = threading.Thread(target=run, args=("second", FakeClient([])))
    second.start()
    second.join(0.5)
    assert second.is_alive(), "the second recording did not wait for the lock"
    first_client.release.set()
    first.join(10)
    second.join(10)
    assert outcomes["first"].result == "recorded"
    assert outcomes["second"].result == "nothing_new"
    assert len(sources(config)) == 1


@pytest.mark.slow
def test_dois_processos_gravando_a_mesma_transcricao_terminam_sem_event_duplicado(
    config, transcript, tmp_path
):
    conversation(transcript, [PHRASE, "Entendi."])
    env = {**os.environ, "LLM_MEMORY_HOME": str(config.home)}
    command = [sys.executable, str(HERE / "record_with_fakes.py"), str(tmp_path), str(transcript)]
    processes = [subprocess.Popen(command, env=env) for _ in range(2)]
    assert [p.wait(timeout=120) for p in processes] == [0, 0]
    assert len(sources(config)) == 1
    assert sorted(r["result"] for r in lines(config)) == ["nothing_new", "recorded"]


def test_falha_da_api_vai_ao_registro_sem_texto_da_conversa(config, transcript):
    conversation(transcript, [PHRASE, "Entendi."])
    error = LLMError(f"overloaded: {PHRASE}")
    outcome = record_transcript(
        config,
        transcript,
        event="session-end",
        client_factory=factory(FakeClient([error]), FakeClient([])),
    )
    assert (outcome.result, outcome.code) == ("failed", "LLMError")
    (line,) = lines(config)
    assert (line["event"], line["session_id"], line["code"]) == (
        "session-end",
        "sessao",
        "LLMError",
    )
    assert PHRASE not in registry.registry_path(config.home).read_text(encoding="utf-8")
    assert sources(config) == []


def test_formato_desconhecido_vai_ao_registro_com_tipo_e_linha_sem_texto(config, transcript):
    block = {"type": "hologram", "text": PHRASE}
    write_rows(transcript, [row("user", PHRASE), row("assistant", [block])])
    outcome = record_transcript(config, transcript, event="pre-compact", client_factory=no_api)
    assert (outcome.result, outcome.code) == ("failed", "TranscriptError")
    (line,) = lines(config)
    assert line["detail"] == "line 2: unknown content block type 'hologram' in assistant line"
    assert PHRASE not in registry.registry_path(config.home).read_text(encoding="utf-8")


def test_excecao_inesperada_vira_failed_e_sobe(config, transcript):
    conversation(transcript, [PHRASE, "Entendi."])
    with pytest.raises(RuntimeError):
        record_transcript(
            config,
            transcript,
            event="record",
            client_factory=factory(FakeClient([RuntimeError("x")]), FakeClient([])),
        )
    assert lines(config)[0]["code"] == "RuntimeError"


def test_falha_no_segundo_trecho_registra_o_que_ja_foi_gravado(config, transcript, monkeypatch):
    monkeypatch.setattr("llm_memory.claude_code.record.chunks", _small_chunks)
    conversation(transcript, [PHRASE, "Entendi.", "Outra coisa.", "Certo."])
    outcome = record_transcript(
        config,
        transcript,
        event="session-end",
        client_factory=factory(FakeClient([REPLY, LLMError("x")]), FakeClient([])),
    )
    assert (outcome.result, outcome.events) == ("failed", 1)
    assert [(r["result"], r.get("events")) for r in lines(config)] == [
        ("recorded", 1),
        ("failed", 1),
    ]
    assert [s for s, _ in sources(config)] == ["claude-code:sessao:2"]


def _small_chunks(turns, after_line=0):
    from llm_memory.claude_code.transcript import chunks

    return chunks(turns, after_line, max_chars=len(PHRASE) + 40)


def test_recuperacao_so_marca_na_primeira_vez_e_grava_so_o_alterado_depois(config, tmp_path):
    projects = tmp_path / "projetos"
    old = conversation(projects / "p1" / "antiga.jsonl", [PHRASE, "Entendi."])
    first = recover(config, projects, client_factory=no_api)
    assert first.result == "nothing_new"
    assert not Layout(config.home).db_path.exists()
    os.utime(old, (time.time() - 3600,) * 2)  # sessão anterior à marca: não entra
    new = conversation(projects / "p2" / "nova.jsonl", [PHRASE, "Entendi."])
    sub = conversation(projects / "p2" / "nova" / "subagents" / "agent-1.jsonl", [PHRASE, "x"])
    os.utime(new, (time.time() + 60,) * 2)
    os.utime(sub, (time.time() + 60,) * 2)
    second = recover(
        config,
        projects,
        client_factory=factory(FakeClient([REPLY]), FakeClient([]), FakeClient([])),
    )
    assert (second.result, second.events) == ("recorded", 1)
    assert [s for s, _ in sources(config)] == ["claude-code:nova:2"]
    assert [r["event"] for r in lines(config)] == ["recovery", "session-start", "recovery"]
    assert lines(config)[-1]["sessions"] == 1


def test_recuperacao_com_falha_nao_avanca_a_marca(config, tmp_path):
    projects = tmp_path / "projetos"
    projects.mkdir()
    recover(config, projects, client_factory=no_api)
    mark = registry.last_recovery(registry.read(config.home))
    broken = write_rows(projects / "p1" / "ruim.jsonl", ["{"])
    os.utime(broken, (time.time() + 60,) * 2)
    outcome = recover(config, projects, client_factory=no_api)
    assert (outcome.result, outcome.code) == ("failed", "SessionsFailed")
    assert registry.last_recovery(registry.read(config.home)) == mark
    retry = recover(config, tmp_path / "ausente", client_factory=no_api)
    assert (retry.result, retry.code) == ("failed", "NotADirectoryError")


def test_recuperacao_consolida_o_pending_que_sobrou(config, transcript):
    conversation(transcript, ["Ana mora no Rio", "Entendi."])
    record_transcript(
        config,
        transcript,
        event="session-end",
        client_factory=factory(FakeClient([RIO]), FakeClient([])),
    )
    conversation(transcript, ["Ana mora no Rio", "Entendi.", PHRASE, "Anotado."])
    stuck = record_transcript(
        config,
        transcript,
        event="session-end",
        client_factory=factory(FakeClient([REPLY]), FakeClient([LLMError("down")])),
    )
    assert stuck.pending == 1
    registry.append(config.home, event="recovery", result="nothing_new")
    done = recover(config, transcript.parent.parent, client_factory=factory(FakeClient(SUPERSEDE)))
    assert (done.result, done.pending) == ("nothing_new", 0)


def test_registro_ou_source_malformado_e_falha_visivel_sem_gravar(config, transcript):
    conversation(transcript, [PHRASE, "Entendi."])
    config.home.mkdir()
    registry.registry_path(config.home).write_text("{\n", encoding="utf-8")
    broken_log = record_transcript(config, transcript, event="record", client_factory=no_api)
    assert broken_log.code == "RegistryError"
    registry.registry_path(config.home).unlink()
    with Store.open(Layout(config.home)) as store:
        store.add_event("texto", None, "claude-code:sessao:x", "2026-12-11T00:00:00Z")
    broken_source = record_transcript(config, transcript, event="record", client_factory=no_api)
    assert broken_source.code == "IngestionError"
