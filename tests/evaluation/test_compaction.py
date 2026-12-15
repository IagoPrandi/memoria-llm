"""Compactação e contexto truncado (PRD E9, §5.6, M9.5.1 e M9.5.2): `FakeClient`."""

import pytest

from llm_memory.evaluation.answer import (
    SCHEMA,
    SYSTEM_FLAT_DATED,
    SYSTEM_HISTORY,
    estimate_tokens,
)
from llm_memory.evaluation.compaction import (
    COMPACT_AT,
    SEPARATOR,
    SUMMARY_MAX,
    SUMMARY_PROMPT,
    CompactionError,
    answer_from_history,
    compact,
    history_context,
    session_block,
    truncate,
)
from llm_memory.evaluation.dataset import Question, SessionEvent
from llm_memory.llm import FakeClient

SUMMARY = {"summary": "SUMMARY"}


def event(day: int, chars: int = 301) -> SessionEvent:
    """Sessão de `chars` caracteres de texto; com 301 o bloco (`Session date: …` e texto) tem 326
    caracteres, e dois blocos e o separador, 654 = 218 *tokens* estimados exatos."""
    return SessionEvent("x" * (chars - 1) + str(day % 10), f"2023-05-{day:02d}T07:15:00", f"s{day}")


def question() -> Question:
    return Question(
        question_id="q1",
        question="QUESTION-MARKER?",
        answer="EXPECTED-MARKER",
        question_date="2023/07/01 (Sat) 09:00",
        abstention=False,
        events=(),
        evidence=(),
    )


def test_the_constants_and_the_summary_prompt_are_those_of_the_prd():
    assert (COMPACT_AT, SUMMARY_MAX) == (150_000, 10_000)
    assert SUMMARY_PROMPT.startswith("You are compacting a long conversation history")
    assert SUMMARY_PROMPT.endswith("Be dense and factual; no commentary.")
    assert "You do not know what will be asked." in SUMMARY_PROMPT


def test_a_session_is_preceded_by_its_date():
    assert session_block(event(2)) == f"Session date: 2023-05-02\n{event(2).text}"


def test_without_overflow_there_is_no_summary_and_the_sessions_keep_the_date_order():
    client = FakeClient([])

    result = compact(client, [event(3), event(1), event(2)], compact_at=1000)

    assert client.calls == []
    assert result.summary is None
    assert result.sessions == tuple(session_block(event(d)) for d in (1, 2, 3))
    assert (result.summaries, result.input_tokens, result.output_tokens) == (0, 0, 0)
    assert history_context(result) == SEPARATOR.join(result.sessions)


def test_the_summary_comes_before_the_session_that_would_pass_the_window_and_replaces_everything():
    client = FakeClient([SUMMARY, {"summary": "SUMMARY-2"}])
    events = [event(d) for d in range(1, 6)]
    blocks = [session_block(e) for e in events]

    result = compact(client, events, compact_at=250)

    first, second = client.calls
    assert first["system"] == SUMMARY_PROMPT == second["system"]
    assert first["max_tokens"] == SUMMARY_MAX == second["max_tokens"]
    assert first["messages"] == [{"role": "user", "content": SEPARATOR.join(blocks[:2])}]
    assert second["messages"][0]["content"] == (
        "Summary of the earlier conversation:\nSUMMARY" + SEPARATOR + SEPARATOR.join(blocks[2:4])
    )
    assert (result.summary, result.sessions, result.summaries) == ("SUMMARY-2", (blocks[4],), 2)
    assert (result.input_tokens, result.output_tokens) == (200, 20)
    assert history_context(result) == (
        "Summary of the earlier conversation:\nSUMMARY-2" + SEPARATOR + blocks[4]
    )


def test_a_context_exactly_at_the_window_is_not_summarized_and_one_token_above_is():
    events = [event(1), event(2)]
    at_limit = FakeClient([])

    compact(at_limit, events, compact_at=218)
    above = FakeClient([SUMMARY])
    compact(above, events, compact_at=217)

    assert at_limit.calls == []
    assert len(above.calls) == 1


def test_a_session_above_the_window_alone_is_an_explicit_error_and_nothing_is_cut():
    client = FakeClient([])

    with pytest.raises(CompactionError, match=r"session of 109 estimated tokens .* limit of 100"):
        compact(client, [event(1, chars=300)], compact_at=100)

    assert client.calls == []


def test_before_each_summary_the_callback_gets_the_usage_so_far_and_can_stop_the_call():
    events = [event(d) for d in range(1, 6)]
    seen = []
    client = FakeClient([SUMMARY, SUMMARY])

    compact(
        client,
        events,
        compact_at=250,
        before_summary=lambda *usage: seen.append((len(client.calls), usage)),
    )

    assert seen == [(0, (0, 0, 0)), (1, (1, 100, 10))]

    def stop(*usage):
        raise RuntimeError("stop")

    refusing = FakeClient([SUMMARY])
    with pytest.raises(RuntimeError, match="stop"):
        compact(refusing, events, compact_at=250, before_summary=stop)
    assert refusing.calls == []


def test_the_compaction_does_not_receive_the_question():
    client = FakeClient([SUMMARY])
    compact(client, [event(d) for d in range(1, 4)], compact_at=250)

    (call,) = client.calls
    text = call["system"] + call["messages"][0]["content"]
    for marker in ("QUESTION-MARKER", "EXPECTED-MARKER", "2023/07/01"):
        assert marker not in text


def test_raw_truncated_keeps_the_most_recent_whole_sessions_in_date_order():
    events = [event(d) for d in (4, 1, 3, 2)]  # fora de ordem
    blocks = {d: session_block(event(d)) for d in (1, 2, 3, 4)}

    assert truncate(events, compact_at=330) == [blocks[2], blocks[3], blocks[4]]  # 328 tokens
    assert truncate(events, compact_at=327) == [blocks[3], blocks[4]]  # três dariam 328
    assert truncate(events, compact_at=1000) == [blocks[d] for d in (1, 2, 3, 4)]


def test_raw_truncated_at_the_window_fits_and_one_token_above_does_not():
    events = [event(1), event(2)]

    assert len(truncate(events, compact_at=218)) == 2
    assert len(truncate(events, compact_at=217)) == 1


def test_raw_truncated_stops_at_the_first_session_that_does_not_fit_without_gaps():
    old, big, new = event(1, chars=30), event(2, chars=900), event(3, chars=30)
    # as duas pequenas e o separador cabem em 40 *tokens*, mas a grande não cabe entre elas
    assert truncate([old, big, new], compact_at=40) == [session_block(new)]


def test_raw_truncated_with_the_latest_session_above_the_window_is_an_explicit_error():
    with pytest.raises(CompactionError, match="does not fit"):
        truncate([event(1), event(2, chars=900)], compact_at=100)


def test_the_answer_message_has_the_date_the_history_and_the_question_with_no_memories_phrase():
    client = FakeClient([{"answer": "ANSWER"}])

    answer = answer_from_history(client, question(), "HISTORY")

    (call,) = client.calls
    assert call["messages"] == [
        {
            "role": "user",
            "content": "Today is 2023/07/01 (Sat) 09:00.\n\nConversation history:\nHISTORY\n\n"
            "Question: QUESTION-MARKER?",
        }
    ]
    assert call["system"] == SYSTEM_HISTORY
    assert call["schema"] == SCHEMA
    assert "EXPECTED-MARKER" not in call["messages"][0]["content"]
    assert (answer.text, answer.input_tokens, answer.output_tokens) == ("ANSWER", 100, 10)
    assert SYSTEM_HISTORY == (
        "Answer the user's question using only the conversation history below: a summary of the "
        "earlier sessions, if there is one, followed by the most recent sessions. Be brief: one "
        "short sentence with the answer. If the history does not contain the answer, say you "
        "don't know. When the history contradicts itself, the more recent information prevails."
    )
    assert "memories" not in SYSTEM_HISTORY
    assert SYSTEM_HISTORY != SYSTEM_FLAT_DATED


def test_no_message_of_the_compaction_or_the_answer_passes_the_window_plus_the_summary_size():
    # 30 sessões de 20 mil *tokens* (600 mil no total) e resumos do tamanho máximo
    events = [event(d, chars=60_000) for d in range(1, 31)]
    full_summary = {"summary": "s" * (SUMMARY_MAX * 3)}  # SUMMARY_MAX *tokens* estimados
    client = FakeClient([full_summary] * 10)

    result = compact(client, events)

    assert result.summaries >= 4
    limit = COMPACT_AT + SUMMARY_MAX
    for call in client.calls:
        assert estimate_tokens(call["messages"][0]["content"]) <= COMPACT_AT
    answers = FakeClient([{"answer": "A"}, {"answer": "B"}])
    answer_from_history(answers, question(), history_context(result))
    answer_from_history(answers, question(), SEPARATOR.join(truncate(events)))
    for call in answers.calls:
        message = estimate_tokens(call["messages"][0]["content"])
        assert message <= limit
    assert estimate_tokens(history_context(result)) <= limit
    assert sum(len(s) for s in truncate(events)) <= COMPACT_AT * 3
