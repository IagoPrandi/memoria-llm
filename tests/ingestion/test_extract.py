"""Extração e novas tentativas (PRD E2, §5.5, M2.3.2), com o `FakeClient`."""

import json

import pytest

from llm_memory.ingestion import extract as extract_module
from llm_memory.ingestion.extract import MAX_RETRIES, SCHEMA, SYSTEM_PROMPT, extract
from llm_memory.llm import FakeClient, LLMError

TEXT = "Ana decidiu se mudar para Santos.\nBia continua em Recife, apesar do frio."
SENTINEL = "sentinel-text-must-not-appear"
RETRY_TAIL = (
    "\nReturn all memories again in the same order, copying those excerpts exactly from the "
    "event text (or choosing other spans that are exact copies)."
)


def reply(*memories):
    return {
        "memories": [
            {"title": title, "description": "d", "excerpts": list(excerpts)}
            for title, excerpts in memories
        ]
    }


GOOD_1 = ("Ana moved to Santos.", ["decidiu se mudar para Santos"])
GOOD_2 = ("Bia lives in Recife.", ["Bia continua em Recife"])
BAD_1 = ("Ana moved to Santos.", ["Ana resolveu ir para Santos"])


def test_a_fully_literal_reply_needs_one_call():
    client = FakeClient([reply(GOOD_1, GOOD_2)])

    result = extract(client, TEXT)

    assert result.memories == (
        ("Ana moved to Santos.", "d", ("decidiu se mudar para Santos",)),
        ("Bia lives in Recife.", "d", ("Bia continua em Recife",)),
    )
    assert (result.calls, result.discarded, result.discard_reasons) == (1, 0, ())
    assert (result.input_tokens, result.output_tokens) == (100, 10)


def test_the_output_schema_requires_a_string_description():
    item = SCHEMA["properties"]["memories"]["items"]

    assert item["required"] == ["title", "description", "excerpts"]
    assert item["properties"]["description"]["type"] == "string"


def test_the_first_call_sends_the_prompt_the_schema_and_the_event():
    client = FakeClient([reply(GOOD_1)])

    extract(client, TEXT)

    call = client.calls[0]
    assert call["system"] == SYSTEM_PROMPT
    assert call["schema"] is SCHEMA
    assert call["messages"] == [{"role": "user", "content": f"<event>\n{TEXT}\n</event>"}]


def test_the_system_prompt_has_the_title_rule_of_m6_2():
    assert SYSTEM_PROMPT.startswith("You extract long-term memories from the text of an event")
    assert SYSTEM_PROMPT.endswith("Prefer short spans (a clause or a sentence).")
    assert "The title must state every value its excerpts give" in SYSTEM_PROMPT
    assert "One fact per memory" in SYSTEM_PROMPT
    assert '"The user has had the cat Luna for about 9 months."' in SYSTEM_PROMPT
    assert "no dates unless they are the fact itself" not in SYSTEM_PROMPT


def test_a_paraphrase_is_fixed_by_the_first_retry():
    first = reply(BAD_1, GOOD_2)
    client = FakeClient([first, reply(GOOD_1, GOOD_2)])

    result = extract(client, TEXT)

    assert len(result.memories) == 2
    assert (result.calls, result.discarded) == (2, 0)
    assert (result.input_tokens, result.output_tokens) == (200, 20)
    messages = client.calls[1]["messages"]
    assert messages[1] == {"role": "assistant", "content": json.dumps(first, ensure_ascii=False)}
    assert messages[2] == {
        "role": "user",
        "content": "Some excerpts are not exact copies of the event text:\n"
        "memory 1: excerpts 1 are not exact copies" + RETRY_TAIL,
    }


def test_a_paraphrase_is_fixed_by_the_second_retry():
    client = FakeClient([reply(BAD_1), reply(BAD_1), reply(GOOD_1)])

    result = extract(client, TEXT)

    assert result.memories == (("Ana moved to Santos.", "d", ("decidiu se mudar para Santos",)),)
    assert (result.calls, result.discarded) == (3, 0)
    assert len(client.calls[2]["messages"]) == 5


def test_a_paraphrase_after_two_retries_discards_only_that_memory():
    client = FakeClient([reply(BAD_1, GOOD_2), reply(BAD_1, GOOD_2), reply(BAD_1, GOOD_2)])

    result = extract(client, TEXT)

    assert result.memories == (("Bia lives in Recife.", "d", ("Bia continua em Recife",)),)
    assert (result.calls, result.discarded) == (MAX_RETRIES + 1, 1)
    assert result.discard_reasons == ("excerpts not literal",)
    assert len(client.calls) == 3  # o FakeClient falharia numa 4.ª chamada


def test_all_memories_discarded_leaves_an_empty_result():
    client = FakeClient([reply(BAD_1)] * 3)

    result = extract(client, TEXT)

    assert (result.memories, result.discarded, result.calls) == ((), 1, 3)


def test_retry_lines_cover_each_refusal_form():
    bad = ("Ana.", ["decidiu", "inventado", "Recife", "outro inventado"])
    client = FakeClient(
        [
            reply(bad, ("Bia.", []), ("x" * 301, ["Recife"]), ("Ok.", ["Recife"]), BAD_1),
            reply(GOOD_1),
        ]
    )

    extract(client, TEXT)

    retry = client.calls[1]["messages"][2]["content"]
    assert retry == (
        "Some excerpts are not exact copies of the event text:\n"
        "memory 1: excerpts 2, 4 are not exact copies\n"
        "memory 2: no excerpts\n"
        "memory 3: invalid title\n"
        "memory 5: excerpts 1 are not exact copies" + RETRY_TAIL
    )


def test_discard_reasons_are_distinct_and_sorted():
    final = reply(("x" * 301, ["Recife"]), ("Bia.", []), BAD_1, ("Y." * 200, ["Recife"]))
    client = FakeClient([final] * 3)

    result = extract(client, TEXT)

    assert result.discarded == 4
    assert result.discard_reasons == ("excerpts not literal", "invalid title", "no excerpts")


def test_equal_titles_become_one_memory():
    client = FakeClient([reply(GOOD_1, ("Ana moved to Santos.", ["Bia continua em Recife"]))])

    result = extract(client, TEXT)

    assert result.memories == (
        ("Ana moved to Santos.", "d", ("decidiu se mudar para Santos", "Bia continua em Recife")),
    )


def test_an_empty_list_of_memories_is_accepted_without_retry():
    client = FakeClient([reply()])

    result = extract(client, TEXT)

    assert (result.memories, result.calls, result.discarded) == ((), 1, 0)


def test_a_client_error_propagates():
    client = FakeClient([reply(BAD_1), LLMError("boom")])

    with pytest.raises(LLMError, match="boom"):
        extract(client, TEXT)


def test_the_retry_limit_is_two():
    assert extract_module.MAX_RETRIES == 2
