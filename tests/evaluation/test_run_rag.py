"""Condição `rag` no `eval` (PRD E11, M11.3.1 e M11.3.2): LLM falso e *embeddings* falsos, sem
rede e sem chave; os valores esperados foram calculados à mão (comentários)."""

import json
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from llm_memory.evaluation.answer import (
    AGENT,
    AGENT_CHECKED,
    ALL_CONDITIONS,
    FLAT_DATED,
    RAG,
    SYSTEM_RAG,
)
from llm_memory.evaluation.dataset import Dataset, EvidenceTurn, Question, SessionEvent
from llm_memory.evaluation.embeddings import EmbeddingError
from llm_memory.evaluation.judge import assignment
from llm_memory.evaluation.pricing import PricingError, cost_usd
from llm_memory.evaluation.run import (
    QUERY_INSTRUCTION,
    RESULT_NAME,
    STAGES,
    CostCeilingError,
    EvalError,
    format_summary,
    run_eval,
)
from llm_memory.llm import FakeClient, scripted_turn

MODELS = {
    "extraction": "claude-haiku-5-5",
    "consolidation": "claude-sonnet-5-5",
    "answer": "claude-sonnet-5-5",
    "judge": "claude-haiku-5-5",
}
WITH_RAG = (RAG, AGENT, AGENT_CHECKED, FLAT_DATED)
WITHOUT_RAG = (AGENT, AGENT_CHECKED, FLAT_DATED)
SELECTED = tuple(c for c in ALL_CONDITIONS if c in WITH_RAG)  # a ordem do juiz
TEMPORAL, SEEN = "temporal-reasoning", "knowledge-update"
OLD = {
    "memories": [
        {
            "title": "The user swims 20 laps.",
            "description": "The user swims 20 laps.",
            "excerpts": ["I swim 20 laps"],
        }
    ]
}
NEW = {
    "memories": [
        {
            "title": "The user swims 40 laps.",
            "description": "The user swims 40 laps.",
            "excerpts": ["I swim 40 laps"],
        }
    ]
}
CORRECT, WRONG = "correct", "wrong"
# por chamada do `FakeClient`: 100 *tokens* de entrada e 10 de saída
TOKENS = (100, 10)
BUILD_COST = (  # 2 chamadas de extração (Haiku) e 2 de consolidação (Sonnet)
    cost_usd("claude-haiku-5-5", 200, 20) + cost_usd("claude-sonnet-5-5", 200, 20)
)


class Tick:
    """Relógio que avança 0,25 s a cada leitura: todo intervalo medido entre duas leituras
    seguidas vale 0,25."""

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        self.now += 0.25
        return self.now


def make_question(question_id="q1", question_type=TEMPORAL) -> Question:
    events = (
        SessionEvent(
            "User: I swim 20 laps at the pool.\n\nAssistant: Nice work.",
            "2023-05-02T07:15:00",
            "longmemeval:old",
        ),
        SessionEvent(
            "User: I swim 40 laps at the pool now.\n\nAssistant: Great progress.",
            "2023-06-20T18:30:00",
            "longmemeval:new",
        ),
    )
    return Question(
        question_id=question_id,
        question="How many laps do I swim now?",
        answer="EXPECTED-ANSWER-MARKER",
        question_date="2023/07/01 (Sat) 09:00",
        abstention=False,
        events=events,
        evidence=(EvidenceTurn("older", "EVIDENCE-OLD-MARKER"),),
        question_type=question_type,
    )


def make_dataset(*questions: Question) -> Dataset:
    return Dataset(
        sha256="ab" * 32,
        questions=questions,
        default_ids=tuple(q.question_id for q in questions),
        full_sessions=True,
    )


def judge_reply(question_id, labels, conditions=SELECTED):
    letters = "abcdefg"
    reply = {
        f"label_{letters[i]}": labels[condition]
        for i, condition in enumerate(assignment(question_id, conditions))
    }
    return {**reply, "asks_for": "current"}


def clients_for(labels_by_question, *, conditions=SELECTED, rag_answer="RAG-ANSWER"):
    script: dict[str, list] = {stage: [] for stage in STAGES}
    for question_id, labels in labels_by_question.items():
        script["extraction"] += [OLD, NEW]
        script["consolidation"] += [
            {"links": [{"memory": "2", "related": ["1"]}]},
            {"decisions": [{"memory": "2", "outcome": "supersede", "target": "1"}]},
        ]
        script["answer"] += [
            scripted_turn(tool_calls=[("open_memory", {"id": 2})]),
            scripted_turn("ANSWER-AGENT"),
            scripted_turn("ANSWER-AGENT-CHECKED"),
            {"answer": "ANSWER-FLAT"},
        ]
        if RAG in conditions:
            script["answer"].append({"answer": rag_answer})
        script["judge"].append(judge_reply(question_id, labels, conditions))
    return {stage: FakeClient(replies) for stage, replies in script.items()}


def all_labels(rag, checked=CORRECT, flat=WRONG):
    return {RAG: rag, AGENT: CORRECT, AGENT_CHECKED: checked, FLAT_DATED: flat}


def run(dataset, out, clients, **kwargs):
    kwargs.setdefault("max_cost_usd", 100.0)
    kwargs.setdefault("conditions", WITH_RAG)
    kwargs.setdefault("clock", Tick())
    kwargs.setdefault("now", datetime(2026, 12, 17, tzinfo=UTC))
    return run_eval(dataset, out=out, clients=clients, models=MODELS, **kwargs)


def read_result(out, question_id="q1") -> dict:
    return json.loads((out / question_id / RESULT_NAME).read_text(encoding="utf-8"))


def calls(clients) -> int:
    return sum(len(client.calls) for client in clients.values())


@pytest.fixture
def out(tmp_path):
    return tmp_path / "saida"


# --- M11.3.1: a etapa de recuperação -------------------------------------------------------


def test_rag_gets_the_retrieved_context_the_same_reader_and_the_same_judge(out, fake_embedder):
    clients = clients_for({"q1": all_labels(CORRECT)})
    embedder = fake_embedder(prompt_tokens=(100_000,))

    run(make_dataset(make_question()), out, clients, embedder=embedder)

    (texts,) = embedder.calls  # chunks e pergunta numa só chamada
    assert texts[-1] == QUERY_INSTRUCTION + "How many laps do I swim now?"  # D-E11-14
    assert QUERY_INSTRUCTION.startswith("Instruct: Given a question about a user's past")
    assert len(texts) == 3 and all(not t.startswith("Instruct:") for t in texts[:-1])
    assert (
        texts[0]
        == "[2023-05-02T07:15:00]\nUser: I swim 20 laps at the pool.\n\nAssistant: Nice work."
    )
    reader = clients["answer"].calls[-1]  # a última chamada do leitor é a da `rag`
    message = reader["messages"][0]["content"]
    assert message.startswith("Today is 2023/07/01 (Sat) 09:00.")
    assert "User: I swim 40 laps at the pool now." in message
    assert "EXPECTED-ANSWER-MARKER" not in message and "EVIDENCE-OLD-MARKER" not in message
    assert "RAG-ANSWER" in clients["judge"].calls[0]["messages"][0]["content"]
    entry = read_result(out)["conditions"][RAG]
    assert entry["answer"] == "RAG-ANSWER" and entry["label"] == CORRECT
    assert entry["status"] == "answered" and entry["calls"] == 1
    assert (entry["input_tokens"], entry["output_tokens"]) == TOKENS
    assert entry["chunks_total"] == 2
    assert entry["chunks"] == [[0, 0], [1, 0]]  # sessão e posição, em ordem de leitura
    assert entry["estimated_tokens"] == -(-(len(texts[0]) + len(texts[1]) + 2) // 3)
    assert entry["embeddings"] == {
        "model": "qwen/qwen3-embedding-8b",
        "prompt_tokens": 100_000,
        "cost_usd": pytest.approx(0.001),  # 100 mil × US$ 0,01 por milhão
        "api_cost_usd": None,
        "cached_vectors": 0,
        "api_vectors": 3,
        "api_requests": 1,
        "api_seconds": 0.4,
        "concurrency": 2,
    }


def test_the_rag_reader_gets_its_own_instruction_and_the_conversation_excerpts_header(
    out, fake_embedder
):
    clients = clients_for({"q1": all_labels(CORRECT)})

    run(make_dataset(make_question()), out, clients, embedder=fake_embedder())

    reader = clients["answer"].calls[-1]
    assert reader["system"] == SYSTEM_RAG  # D-E11-17
    assert "conversation excerpts below" in SYSTEM_RAG and "more recent" in SYSTEM_RAG
    assert "\n\nConversation excerpts:\n[2023-05-02T07:15:00]" in reader["messages"][0]["content"]
    assert "Memories:" not in reader["messages"][0]["content"]
    flat = clients["answer"].calls[-2]  # as outras condições seguem como estavam
    assert "\n\nMemories:\n" in flat["messages"][0]["content"]


def test_the_api_reported_cost_is_kept_beside_the_cost_from_the_price_table(out, fake_embedder):
    run(
        make_dataset(make_question()),
        out,
        clients_for({"q1": all_labels(CORRECT)}),
        embedder=fake_embedder(api_cost=0.00123, concurrency=3),
    )

    embeddings = read_result(out)["conditions"][RAG]["embeddings"]
    assert embeddings["api_cost_usd"] == 0.00123
    assert embeddings["cost_usd"] == pytest.approx(0.001)
    assert embeddings["concurrency"] == 3


def test_latency_is_recorded_per_stage_in_the_three_conditions(out, fake_embedder):
    run(
        make_dataset(make_question()),
        out,
        clients_for({"q1": all_labels(CORRECT)}),
        embedder=fake_embedder(api_seconds=(0.4,)),
    )

    conditions = read_result(out)["conditions"]
    # cada intervalo medido vale 0,25; a recuperação soma o *chunking* e a classificação locais
    # (2 × 0,25) e os 0,4 s dos pedidos à API
    assert conditions[RAG]["latency_seconds"] == {
        "retrieval": pytest.approx(0.9),
        "reader": 0.25,
        "judge": 0.25,
    }
    for condition in (AGENT_CHECKED, FLAT_DATED):  # sem etapa de recuperação própria
        assert conditions[condition]["latency_seconds"] == {
            "retrieval": None,
            "reader": 0.25,
            "judge": 0.25,
        }
    assert read_result(out)["judge_seconds"] == 0.25


@pytest.mark.parametrize(("cached", "expected"), [(0, 0.9), (2, None)])
def test_retrieval_latency_leaves_the_cache_read_out_and_is_null_with_a_cached_vector(
    out, fake_embedder, cached, expected
):
    clock = Tick()
    # o `embed` inteiro (que inclui ler o cache) demoraria 100 s: nada disso entra na recuperação
    embedder = fake_embedder(
        api_seconds=(0.4,),
        cached=(cached,),
        on_embed=lambda: setattr(clock, "now", clock.now + 100),
    )

    run(
        make_dataset(make_question()),
        out,
        clients_for({"q1": all_labels(CORRECT)}),
        embedder=embedder,
        clock=clock,
    )

    entry = read_result(out)["conditions"][RAG]
    assert entry["latency_seconds"]["retrieval"] == pytest.approx(expected)
    assert entry["embeddings"]["cached_vectors"] == cached
    assert entry["latency_seconds"]["reader"] == 0.25


def test_the_embeddings_cost_is_in_the_question_cost_and_in_the_ceiling(out, fake_embedder):
    # custo de uma pergunta sem os *embeddings*: construção, 3 respostas e o juiz (Haiku)
    answers = cost_usd("claude-sonnet-5-5", 300 + 100 + 100, 30 + 10 + 10)
    base = BUILD_COST + answers + cost_usd("claude-haiku-5-5", *TOKENS)
    clients = clients_for({"q1": all_labels(CORRECT), "q2": all_labels(CORRECT)})
    embedder = fake_embedder(prompt_tokens=(500_000,))  # US$ 0,005 por pergunta
    dataset = make_dataset(make_question("q1"), make_question("q2"))

    # só os *embeddings* levam a primeira pergunta acima de 0,004: a segunda não começa
    with pytest.raises(CostCeilingError, match="above the limit of US\\$ 0.0040"):
        run(dataset, out, clients, embedder=embedder, max_cost_usd=0.004)

    assert base < 0.004 < base + 0.005
    assert read_result(out)["cost_usd"] == pytest.approx(base + 0.005)
    assert not (out / "q2").exists()
    assert len(embedder.calls) == 1


def test_rag_without_an_embeddings_client_or_with_an_unpriced_model_is_refused_before_any_call(
    out, fake_embedder
):
    clients = clients_for({"q1": all_labels(CORRECT)})
    dataset = make_dataset(make_question())

    with pytest.raises(EvalError, match="rag condition needs an embeddings client"):
        run(dataset, out, clients)
    unpriced = fake_embedder()
    unpriced.model = "other/embedding"
    with pytest.raises(PricingError, match="other/embedding"):
        run(dataset, out, clients, embedder=unpriced)

    assert calls(clients) == 0 and not out.exists()


def test_an_embeddings_failure_stops_the_question_without_a_bm25_only_answer(out, fake_embedder):
    clients = clients_for({"q1": all_labels(CORRECT)})
    failing = fake_embedder(
        error=EmbeddingError("embeddings request for texts 0.. failed: HTTP 401")
    )

    with pytest.raises(EvalError, match="question q1: embeddings request .* HTTP 401"):
        run(make_dataset(make_question()), out, clients, embedder=failing)

    assert len(clients["answer"].calls) == 4  # o `agent` (3 turnos) e a `flat_dated`: nada do `rag`
    assert clients["judge"].calls == [] and not (out / "q1" / RESULT_NAME).exists()


def test_a_session_outside_the_turn_format_is_an_eval_error_with_the_question_id(
    out, fake_embedder
):
    question = make_question()
    broken = replace(
        question, events=(replace(question.events[0], text="I swim 20 laps at the pool."),)
    )

    with pytest.raises(EvalError, match="question q1: session 0: text does not start"):
        run(
            make_dataset(broken),
            out,
            clients_for({"q1": all_labels(CORRECT)}),
            embedder=fake_embedder(),
        )


# --- M11.3.2: o resumo e as condições de antes ---------------------------------------------


def test_the_summary_separates_the_seen_stratum_and_costs_the_embeddings_in_the_total(
    out, fake_embedder
):
    labels = {
        "q1": all_labels(CORRECT, checked=CORRECT, flat=WRONG),
        "q2": all_labels(WRONG, checked=CORRECT, flat=WRONG),
        "q3": all_labels(CORRECT, checked=WRONG, flat=CORRECT),  # conhecimento já visto
    }
    dataset = make_dataset(
        make_question("q1"), make_question("q2"), make_question("q3", question_type=SEEN)
    )
    embedder = fake_embedder(prompt_tokens=(100_000, 200_000, 600_000))  # US$ 0,001; 0,002; 0,006

    summary = run(dataset, out, clients_for(labels), embedder=embedder)

    comparison = summary["comparison"]
    assert comparison["concurrency"] == [2]
    main, seen = comparison["main"], comparison["seen"]
    assert (main["questions"], seen["questions"]) == (2, 1)
    assert (main["conditions"][RAG]["correct"], seen["conditions"][RAG]["correct"]) == (1, 1)
    # rag × agent_checked nas duas inéditas: q1 as duas certas; q2 só o agent_checked
    pair = main["pairs"]["rag_vs_agent_checked"]
    assert (pair["both"], pair["only_first"], pair["only_second"]) == (1, 0, 1)
    assert pair["mcnemar_p"] == 1.0
    # custo da `rag` por resposta: leitor 0,0003 + embeddings 0,001 e 0,002 (q1, q2); média 0,0023
    rag = main["conditions"][RAG]
    reader = cost_usd("claude-sonnet-5-5", *TOKENS)
    assert rag["cost_per_answer"]["mean"] == pytest.approx(reader + 0.0015)
    assert rag["cost_per_answer"]["median"] == pytest.approx(reader + 0.0015)
    assert rag["total"]["without_construction"] == pytest.approx(2 * reader + 0.003)
    assert rag["cost_per_correct"]["with_construction"] == pytest.approx(2 * reader + 0.003)
    checked = main["conditions"][AGENT_CHECKED]
    harness = cost_usd("claude-sonnet-5-5", 300, 30)
    assert checked["total"]["with_construction"] == pytest.approx(2 * (harness + BUILD_COST))
    assert checked["cost_per_correct"]["without_construction"] == pytest.approx(harness)
    assert summary["cost"]["embeddings"] == pytest.approx(0.009)
    by_question = [read_result(out, q)["cost_usd"] for q in ("q1", "q2", "q3")]
    assert summary["cost"]["total"] == pytest.approx(sum(by_question))
    text = format_summary(summary)
    assert "Embeddings cost (rag, already in the total): US$ 0.0090" in text
    assert "Main stratum (without knowledge-update): 2 questions" in text
    assert "Questions seen in earlier stages (knowledge-update): 1 questions" in text


def test_conditions_without_rag_have_the_same_results_with_or_without_it_beside_them(
    tmp_path, fake_embedder
):
    labels = {"q1": all_labels(CORRECT)}
    plain = run(
        make_dataset(make_question()),
        tmp_path / "plain",
        clients_for(labels, conditions=tuple(c for c in SELECTED if c != RAG)),
        conditions=WITHOUT_RAG,
    )
    judged = {c: labels["q1"][c] for c in WITHOUT_RAG}
    rag_clients = clients_for({"q1": judged | {RAG: CORRECT}})
    with_rag = run(
        make_dataset(make_question()), tmp_path / "rag", rag_clients, embedder=fake_embedder()
    )

    before, after = read_result(tmp_path / "plain"), read_result(tmp_path / "rag")
    for condition in WITHOUT_RAG:
        assert after["conditions"][condition] == before["conditions"][condition]
    for key in ("memory_ids", "decisions", "outcomes", "per_event", "heads", "asks_for"):
        assert after[key] == before[key]
    assert after["stages"]["extraction"] == before["stages"]["extraction"]
    assert after["stages"]["consolidation"] == before["stages"]["consolidation"]
    assert RAG not in before["conditions"] and "embeddings" not in plain["cost"]
    assert "comparison" not in plain and "Paired comparison" not in format_summary(plain)
    assert with_rag["labels"][AGENT_CHECKED] == plain["labels"][AGENT_CHECKED]
    assert with_rag["cost"]["by_stage"]["extraction"] == plain["cost"]["by_stage"]["extraction"]
    assert after["question_type"] == TEMPORAL


def test_a_complete_question_is_not_redone_and_rag_cannot_join_a_folder_without_it(
    out, fake_embedder
):
    dataset = make_dataset(make_question())
    run(dataset, out, clients_for({"q1": all_labels(CORRECT)}), embedder=fake_embedder())
    again = clients_for({})
    embedder = fake_embedder()

    run(dataset, out, again, embedder=embedder)  # retomada: nada a refazer

    assert calls(again) == 0 and embedder.calls == []
    with pytest.raises(EvalError, match="other conditions"):
        run(dataset, out, again, embedder=embedder, conditions=WITHOUT_RAG)
    assert calls(again) == 0 and embedder.calls == []
