"""Ensaio sem custo da E9 (PRD E9, M9.6.2): o `eval` ponta a ponta, com um cliente falso que
registra cada mensagem, num histórico sintético acima de todos os limiares da escala.

O histórico tem mais de 60 `memory` elegíveis na `consolidation` (busca), mais de 150 `head`s na
leitura (`search_heads`), contexto acima de `FLAT_LIMIT` (`flat_dated` `not_run`) e acima de
`COMPACT_AT` (a `compacted` resume). Princípio 1 (§4): nenhuma chamada recebe uma lista que cresce
com o histórico, e nenhuma mensagem passa do teto estimado de *tokens*."""

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import pytest

from llm_memory.consolidation.candidates import K_PER_NODE, SEARCH_THRESHOLD
from llm_memory.evaluation.answer import (
    ALL_CONDITIONS,
    FLAT_DATED,
    FLAT_LIMIT,
    RAG,
    SYSTEM_FLAT_DATED,
    SYSTEM_HISTORY,
    tokens_for_chars,
)
from llm_memory.evaluation.compaction import COMPACT_AT, SUMMARY_MAX
from llm_memory.evaluation.dataset import Dataset, EvidenceTurn, Question, SessionEvent
from llm_memory.evaluation.run import NOT_RUN, RESULT_NAME, format_summary, run_eval
from llm_memory.harness import CHECK, LIST_LIMIT
from llm_memory.llm import LLMReply, scripted_turn
from llm_memory.read.reader import MAX_SEARCH_LIMIT

EVENTS = 210  # > LIST_LIMIT `head`s; cada `event` dá uma `memory` e todas ficam `head`s
EVENT_CHARS = 3_200  # 210 × 3.200 = 672 mil caracteres: acima de `FLAT_LIMIT` e de `COMPACT_AT`
# as seis condições da E9: a `rag` (E11) tem testes próprios
SIX_CONDITIONS = tuple(c for c in ALL_CONDITIONS if c != RAG)
MODELS = {
    "extraction": "claude-haiku-5-5",
    "consolidation": "claude-sonnet-5-5",
    "answer": "claude-sonnet-5-5",
    "judge": "claude-haiku-5-5",
}
FILLER = "pool water lane stroke breath turn wall lap swim "

# Tetos próprios de cada tipo de chamada, fixos e sem relação com o tamanho do histórico (§4,
# princípio 1): a `consolidation` recebe a `memory` nova e até `K_PER_NODE` candidatos; a leitura,
# o texto do `event` aberto e até `MAX_SEARCH_LIMIT` `head`s por busca.
CEILING_CONSOLIDATION = 5_000
CEILING_READ = 15_000
CEILING_ANSWER = COMPACT_AT + SUMMARY_MAX  # §5.6: a resposta e o resumo da compactação


@dataclass
class Sent:
    kind: str
    tokens: int  # estimados: caracteres ÷ 3, de `system` e todas as mensagens
    candidates: int = 0  # só a chamada 1 da `consolidation`
    text: str = field(default="", repr=False)  # só a 1.ª mensagem de leitura (sem a lista)


class RecordingClient:
    """Cliente falso que responde pelo tipo da chamada e registra o que recebeu."""

    def __init__(self, sent: list[Sent]):
        self.sent = sent

    def _record(self, kind, system, messages, **extra) -> None:
        chars = len(system) + sum(len(str(message["content"])) for message in messages)
        self.sent.append(Sent(kind, tokens_for_chars(chars), **extra))

    def complete_json(self, *, system, messages, schema, max_tokens=None):
        keys = set(schema["properties"])
        if keys == {"memories"}:
            text = messages[0]["content"].removeprefix("<event>\n").removesuffix("\n</event>")
            title = text.split("\n")[0]
            self._record("extraction", system, messages)
            reply = {"memories": [{"title": title, "description": title, "excerpts": [text]}]}
        elif keys == {"links"}:
            item = schema["properties"]["links"]["items"]["properties"]
            candidates = len(item["related"]["items"]["enum"])
            self._record("consolidation", system, messages, candidates=candidates)
            reply = {"links": [{"memory": m, "related": []} for m in item["memory"]["enum"]]}
        elif keys == {"summary"}:
            assert max_tokens == SUMMARY_MAX
            self._record("summary", system, messages)
            reply = {"summary": "Fact " * (SUMMARY_MAX * 3 // 5)}  # o resumo do tamanho máximo
        elif keys == {"answer"}:
            assert system != SYSTEM_FLAT_DATED, "flat_dated must not run above FLAT_LIMIT"
            assert system == SYSTEM_HISTORY
            self._record("history", system, messages)
            reply = {"answer": "ANSWER-HISTORY"}
        else:  # o juiz: `label_a`…, `asks_for`
            self._record("judge", system, messages)
            reply = {key: "correct" for key in keys if key.startswith("label_")}
            reply["asks_for"] = "current"
        return LLMReply(reply, input_tokens=100, output_tokens=10)

    def complete_with_tools(self, *, system, messages, tools):
        searching = "search_heads" in {tool["name"] for tool in tools}
        self._record("read", system, messages, text=messages[0]["content"] if searching else "")
        if messages[-1]["content"] == CHECK:
            return scripted_turn("ANSWER-CHECKED")
        results = sum(isinstance(m["content"], list) and m["role"] == "user" for m in messages)
        if results == 0:
            return scripted_turn(
                tool_calls=[("search_heads", {"query": "swim laps", "limit": MAX_SEARCH_LIMIT})]
            )
        if results == 1:
            return scripted_turn(tool_calls=[("open_event", {"id": 1})])
        return scripted_turn("ANSWER-INITIAL")


def synthetic_question() -> Question:
    start = datetime(2023, 1, 1, 10, 0)
    events = []
    for number in range(EVENTS):
        head = f"Swim record {number:03d} lapfact{number:03d}\n"
        text = (head + FILLER * (EVENT_CHARS // len(FILLER) + 1))[:EVENT_CHARS].rstrip()
        date = (start + timedelta(days=number)).isoformat()
        events.append(SessionEvent(text, date, f"synthetic:{number:03d}"))
    return Question(
        question_id="synthetic",
        question="How many laps did I swim in record 209?",
        answer="EXPECTED",
        question_date="2023/12/01 (Fri) 09:00",
        abstention=False,
        events=tuple(events),
        evidence=(EvidenceTurn("older", "evidence"),),
    )


@pytest.fixture(scope="module")
def rehearsal(tmp_path_factory):
    out = tmp_path_factory.mktemp("ensaio") / "saida"
    question = synthetic_question()
    sent: list[Sent] = []
    client = RecordingClient(sent)
    summary = run_eval(
        Dataset(sha256="ab" * 32, questions=(question,), default_ids=("synthetic",)),
        out=out,
        max_cost_usd=100.0,
        clients=dict.fromkeys(MODELS, client),
        models=MODELS,
        conditions=SIX_CONDITIONS,
    )
    return summary, sent, out


def of_kind(sent, kind):
    return [item for item in sent if item.kind == kind]


def test_the_synthetic_history_is_above_every_threshold(rehearsal):
    summary, sent, _ = rehearsal
    raw_tokens = sum(tokens_for_chars(len(e.text)) for e in synthetic_question().events)

    assert summary["heads_per_question"] == EVENTS > LIST_LIMIT
    assert EVENTS - 1 > SEARCH_THRESHOLD  # elegíveis na última `consolidation`
    assert len(of_kind(sent, "consolidation")) == EVENTS - 1  # o 1.º `event` não tem candidato
    assert raw_tokens > FLAT_LIMIT and raw_tokens > COMPACT_AT


def test_no_message_sent_to_the_fake_client_is_above_its_ceiling(rehearsal):
    _, sent, _ = rehearsal
    ceilings = {
        "extraction": CEILING_CONSOLIDATION,
        "consolidation": CEILING_CONSOLIDATION,
        "read": CEILING_READ,
        "judge": CEILING_CONSOLIDATION,
        "summary": CEILING_ANSWER,
        "history": CEILING_ANSWER,
    }

    assert {item.kind for item in sent} == set(ceilings)
    for item in sent:
        assert item.tokens <= ceilings[item.kind], (item.kind, item.tokens)
        assert item.tokens <= CEILING_ANSWER  # nenhuma passa do teto geral (§4, princípio 1)


def test_per_event_has_the_heads_before_each_event_and_the_summary_the_growth_and_the_bands(
    rehearsal,
):
    summary, _, out = rehearsal
    result = json.loads((out / "synthetic" / RESULT_NAME).read_text("utf-8"))

    # cada `event` deixa uma `head`: antes do `event` n há n `head`s (sem a `memory` que ele cria)
    assert [item["heads_before"] for item in result["per_event"]] == list(range(EVENTS))
    assert [item["event_id"] for item in result["per_event"]] == list(range(1, EVENTS + 1))
    above = EVENTS - SEARCH_THRESHOLD - 1
    growth = summary["consolidation_cost_growth"]["by_question"][0]
    assert growth["events_above_threshold"] == above
    assert growth["ratio"] == pytest.approx(1.0)  # uma chamada de 100/10 *tokens* por `event`
    assert growth["within_limit"] is True
    bands = {band["band"]: band for band in summary["cost_by_heads"]}
    assert {name: band["events"] for name, band in bands.items()} == {
        "0-60": SEARCH_THRESHOLD + 1,
        "61-300": above,
        "301-600": 0,
        "601-900": 0,
        "901+": 0,
    }
    assert bands["61-300"]["input_tokens_per_event"] == 100
    assert "ratio 1.00, within the limit of 1.5" in format_summary(summary)


def test_the_consolidation_gets_only_the_searched_candidates_above_the_threshold(rehearsal):
    _, sent, _ = rehearsal
    calls = of_kind(sent, "consolidation")

    # Até 60 elegíveis, todos (a chamada `n` tem `n` deles); acima, só os `K_PER_NODE` da busca (a
    # `memory` nova é uma e nenhum `title` se repete).
    assert [c.candidates for c in calls[:SEARCH_THRESHOLD]] == list(range(1, SEARCH_THRESHOLD + 1))
    assert {c.candidates for c in calls[SEARCH_THRESHOLD:]} == {K_PER_NODE}


def test_the_read_turns_never_get_the_list_of_all_the_heads(rehearsal):
    summary, sent, _ = rehearsal
    turns = of_kind(sent, "read")

    # `agent_plain` e `agent`/`agent_checked`: busca, `open_event`, resposta e conferência, cada
    assert len(turns) == 2 * 4
    for turn in turns:
        assert f"The memory has {EVENTS} heads." in turn.text
        assert "Result of list_heads" not in turn.text
        assert "swim record 100" not in turn.text.lower()
    assert summary["not_run"][FLAT_DATED] == 1


def test_flat_dated_is_not_run_and_the_compaction_and_the_answers_stay_in_the_window(rehearsal):
    summary, sent, out = rehearsal
    result = json.loads((out / "synthetic" / RESULT_NAME).read_text("utf-8"))

    assert result["conditions"][FLAT_DATED]["status"] == NOT_RUN
    assert result["conditions"][FLAT_DATED]["estimated_tokens"] > FLAT_LIMIT
    summaries = of_kind(sent, "summary")
    assert summaries and len(summaries) == summary["compaction"]["summaries"]
    assert max(item.tokens for item in summaries) <= COMPACT_AT + 200  # contexto + o `system`
    history = of_kind(sent, "history")
    assert len(history) == 2  # `compacted` e `raw_truncated`
    assert max(item.tokens for item in history) <= COMPACT_AT + SUMMARY_MAX
    assert len(of_kind(sent, "judge")) == 1
