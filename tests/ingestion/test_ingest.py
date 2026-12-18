"""`ingest` (PRD E2, §5.5, M2.3.3): do texto bruto ao `event` e às `memory` gravados."""

import pytest

from llm_memory.ingestion.errors import IngestionError, NoValidMemoryError
from llm_memory.ingestion.ingest import IngestResult, TitleWarning, ingest
from llm_memory.llm import FakeClient, LLMError
from llm_memory.storage import Layout, Store

TEXT = "Ana decidiu se mudar para Santos.\nBia continua em Recife, apesar do frio."
SENTINEL = "sentinel-text-must-not-appear"


def reply(*memories):
    return {
        "memories": [
            {"title": t, "description": " ".join(e) or t, "excerpts": list(e)} for t, e in memories
        ]
    }


GOOD_1 = ("Ana moved to Santos.", ["decidiu se mudar para Santos"])
GOOD_2 = ("Bia lives in Recife.", ["Bia continua em Recife"])
BAD_1 = ("Ana moved to Santos.", ["Ana resolveu ir para Santos"])


@pytest.fixture
def store(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as opened:
        yield opened


def counts(store):
    conn = store.db.conn
    return tuple(
        conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in ("events", "heads", "memories", "triggers")
    )


def test_a_literal_reply_saves_the_event_and_its_memories(store):
    client = FakeClient([reply(GOOD_1, GOOD_2)])

    result = ingest(store, client, TEXT, source="chat", occurred_at="2026-01-02")

    assert isinstance(result, IngestResult)
    assert len(result.memory_ids) == 2
    assert (result.discarded, result.calls, result.title_warnings) == (0, 1, ())
    assert (result.input_tokens, result.output_tokens) == (100, 10)
    assert [store.get_head(i).title for i in result.memory_ids] == [GOOD_1[0], GOOD_2[0]]
    row = store.db.conn.execute(
        "SELECT text, occurred_at, source, received_at FROM events WHERE id = ?",
        (result.event_id,),
    ).fetchone()
    assert row[:3] == (TEXT, "2026-01-02", "chat")
    assert row[3].endswith("Z")
    assert [store.triggers_of(i)[0].description for i in result.memory_ids] == [
        "decidiu se mudar para Santos",
        "Bia continua em Recife",
    ]


def test_the_text_is_normalized_before_the_call_and_the_save(store):
    client = FakeClient([reply(("Ana.", ["Santos."]))])

    result = ingest(store, client, b"Ana em Santos.\r\nFim", source=None)

    sent = client.calls[0]["messages"][0]["content"]
    assert sent == "<event>\nAna em Santos.\nFim\n</event>"
    text = store.db.conn.execute(
        "SELECT text FROM events WHERE id = ?", (result.event_id,)
    ).fetchone()[0]
    assert text == "Ana em Santos.\nFim"


@pytest.mark.parametrize(
    ("kwargs", "text", "message"),
    [
        ({}, "   ", "empty"),
        ({"source": "a\nb"}, TEXT, "source contains a line break"),
        ({"occurred_at": "ontem"}, TEXT, "occurred_at is not an ISO 8601"),
    ],
)
def test_invalid_input_is_refused_before_the_llm_is_called(store, kwargs, text, message):
    client = FakeClient([])

    with pytest.raises(IngestionError, match=message):
        ingest(store, client, text, **kwargs)

    assert client.calls == []
    assert counts(store) == (0, 0, 0, 0)


def test_a_paraphrase_is_fixed_on_the_first_retry_and_saved(store):
    client = FakeClient([reply(BAD_1, GOOD_2), reply(GOOD_1, GOOD_2)])

    result = ingest(store, client, TEXT)

    assert (result.calls, result.discarded, len(result.memory_ids)) == (2, 0, 2)


def test_a_paraphrase_after_two_retries_saves_only_the_other_memory(store):
    client = FakeClient([reply(BAD_1, GOOD_2)] * 3)

    result = ingest(store, client, TEXT)

    assert (result.calls, result.discarded) == (3, 1)
    assert result.discard_reasons == ("excerpts not literal",)
    assert [store.get_head(i).title for i in result.memory_ids] == [GOOD_2[0]]
    assert counts(store)[0] == 1


def test_a_persistent_foreign_word_in_the_description_saves_the_memory_marked_as_paraphrase(
    store,
):
    """D-E8-15: a paráfrase persistente grava a `memory` com `paraphrase = 1`, sem descartá-la."""
    foreign = {"title": GOOD_1[0], "description": "will move", "excerpts": GOOD_1[1]}
    good_2 = {"title": GOOD_2[0], "description": " ".join(GOOD_2[1]), "excerpts": GOOD_2[1]}
    client = FakeClient([{"memories": [foreign, good_2]}] * 3)

    result = ingest(store, client, TEXT)

    assert (result.calls, result.discarded, result.discard_reasons) == (3, 0, ())
    assert [store.get_head(i).title for i in result.memory_ids] == [GOOD_1[0], GOOD_2[0]]
    assert [store.triggers_of(i)[0].paraphrase for i in result.memory_ids] == [True, False]
    assert [store.triggers_of(i)[0].description for i in result.memory_ids][0] == "will move"
    assert counts(store)[0] == 1
    assert counts(store)[1] == 2


def test_a_memory_only_with_paraphrase_is_saved_and_the_event_is_not_lost(store):
    foreign = {"title": GOOD_1[0], "description": "will move", "excerpts": GOOD_1[1]}
    client = FakeClient([{"memories": [foreign]}] * 3)

    result = ingest(store, client, TEXT)

    assert result.discarded == 0
    assert store.triggers_of(result.memory_ids[0])[0].paraphrase is True


def test_an_empty_description_never_reaches_the_storage(store):
    empty = {"title": GOOD_1[0], "description": "", "excerpts": GOOD_1[1]}
    client = FakeClient([{"memories": [empty]}] * 3)

    with pytest.raises(NoValidMemoryError) as error:
        ingest(store, client, TEXT)

    assert counts(store) == (0, 0, 0, 0)
    assert error.value.reasons == ("invalid description",)


def test_all_memories_discarded_save_nothing(store):
    client = FakeClient([reply(BAD_1)] * 3)

    with pytest.raises(NoValidMemoryError) as error:
        ingest(store, client, TEXT)

    assert counts(store) == (0, 0, 0, 0)
    assert error.value.discarded == 1
    assert error.value.reasons == ("excerpts not literal",)
    assert (error.value.calls, error.value.input_tokens, error.value.output_tokens) == (3, 300, 30)
    assert str(error.value) == (
        "no valid memory was extracted; nothing was saved; 1 discarded: excerpts not literal"
    )
    assert isinstance(error.value, IngestionError)


def test_an_empty_reply_saves_nothing_and_has_no_discard_detail(store):
    client = FakeClient([reply()])

    with pytest.raises(NoValidMemoryError) as error:
        ingest(store, client, TEXT)

    assert str(error.value) == "no valid memory was extracted; nothing was saved"
    assert counts(store) == (0, 0, 0, 0)


def test_equal_titles_in_one_event_become_one_memory(store):
    client = FakeClient([reply(GOOD_1, ("Ana moved to Santos.", ["Bia continua em Recife"]))])

    result = ingest(store, client, TEXT)

    assert len(result.memory_ids) == 1
    assert counts(store)[1] == 1
    assert store.triggers_of(result.memory_ids[0])[0].excerpts == (
        GOOD_1[1][0],
        "Bia continua em Recife",
    )


def test_a_title_equal_to_an_existing_head_warns_with_the_ids(store):
    first = ingest(store, FakeClient([reply(GOOD_1)]), TEXT)
    client = FakeClient([reply(GOOD_2, GOOD_1)])

    second = ingest(store, client, TEXT)

    assert second.title_warnings == (TitleWarning(2, first.memory_ids),)
    assert len(second.memory_ids) == 2  # o aviso não impede a gravação


def test_the_warning_is_computed_before_the_save(store):
    result = ingest(store, FakeClient([reply(GOOD_1)]), TEXT)

    assert result.title_warnings == ()


def test_an_llm_error_saves_nothing(store):
    client = FakeClient([LLMError("down")])

    with pytest.raises(LLMError):
        ingest(store, client, TEXT)

    assert counts(store) == (0, 0, 0, 0)


def test_messages_never_repeat_the_event_text(store):
    text = f"{SENTINEL} decidiu se mudar"
    client = FakeClient([reply((SENTINEL, ["inventado"]))] * 3)

    with pytest.raises(NoValidMemoryError) as error:
        ingest(store, client, text)

    assert SENTINEL not in str(error.value)
