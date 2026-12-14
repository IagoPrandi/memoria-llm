"""Extração e novas tentativas (PRD E2, §5.5, M2.3.2), com o `FakeClient`."""

import json

import pytest

from llm_memory.ingestion import extract as extract_module
from llm_memory.ingestion.extract import MAX_RETRIES, SCHEMA, SYSTEM_PROMPT, extract
from llm_memory.llm import FakeClient, LLMError

TEXT = "Ana decidiu se mudar para Santos.\nBia continua em Recife, apesar do frio."
SENTINEL = "sentinel-text-must-not-appear"
RETRY_TAIL = (
    "\nReturn all memories again in the same order, copying each excerpt exactly from the "
    "event text (or choosing other spans that are exact copies) and writing each description "
    "only with words from its excerpts or its title."
)


def reply(*memories):
    return {
        "memories": [
            {
                "title": title,
                "description": " ".join(excerpts) or title,  # só palavras dos excerpts ou do title
                "excerpts": list(excerpts),
            }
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
        (
            "Ana moved to Santos.",
            "decidiu se mudar para Santos",
            ("decidiu se mudar para Santos",),
            False,
        ),
        ("Bia lives in Recife.", "Bia continua em Recife", ("Bia continua em Recife",), False),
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
        "content": "Some memories did not pass the checks:\n"
        "memory 1: excerpts 1 are not exact copies" + RETRY_TAIL,
    }


def test_a_paraphrase_is_fixed_by_the_second_retry():
    client = FakeClient([reply(BAD_1), reply(BAD_1), reply(GOOD_1)])

    result = extract(client, TEXT)

    assert result.memories == (
        (
            "Ana moved to Santos.",
            "decidiu se mudar para Santos",
            ("decidiu se mudar para Santos",),
            False,
        ),
    )
    assert (result.calls, result.discarded) == (3, 0)
    assert len(client.calls[2]["messages"]) == 5


def test_a_paraphrase_after_two_retries_discards_only_that_memory():
    client = FakeClient([reply(BAD_1, GOOD_2), reply(BAD_1, GOOD_2), reply(BAD_1, GOOD_2)])

    result = extract(client, TEXT)

    assert result.memories == (
        ("Bia lives in Recife.", "Bia continua em Recife", ("Bia continua em Recife",), False),
    )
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
        "Some memories did not pass the checks:\n"
        "memory 1: excerpts 2, 4 are not exact copies\n"
        "memory 2: no excerpts\n"
        "memory 3: invalid title\n"
        "memory 5: excerpts 1 are not exact copies" + RETRY_TAIL
    )


def reply_described(description, title="Ana moved to Santos."):
    memory = {
        "title": title,
        "description": description,
        "excerpts": ["decidiu se mudar para Santos"],
    }
    return {"memories": [memory]}


def test_the_system_prompt_has_the_description_rule_of_m8_3():
    for part in (
        '- "description": a terse synthesis of the excerpts.',
        "Use only words that appear in the excerpts or in the title",
        'segments separated by ";"',
        "without articles (a, an, the) or linking verbs (is, are, was, were, be)",
        'Example: "17 jan 2020;Ana moved Rio de Janeiro".',
    ):
        assert part in SYSTEM_PROMPT


def test_a_foreign_word_in_the_description_is_fixed_by_the_retry_without_repeating_text():
    client = FakeClient([reply_described(SENTINEL + " Ana"), reply_described("Ana moved Santos")])

    result = extract(client, TEXT)

    assert result.memories == (
        ("Ana moved to Santos.", "Ana moved Santos", ("decidiu se mudar para Santos",), False),
    )
    assert (result.calls, result.discarded) == (2, 0)
    retry = client.calls[1]["messages"][2]["content"]
    assert retry == (
        "Some memories did not pass the checks:\n"
        "memory 1: description has words that are not in the excerpts or the title" + RETRY_TAIL
    )
    assert SENTINEL not in retry


def test_an_empty_description_is_retried_and_a_persistent_one_is_discarded_not_saved():
    client = FakeClient([reply_described(""), reply_described(" ; "), reply_described("")])

    result = extract(client, TEXT)

    assert result.memories == ()
    assert (result.calls, result.discarded) == (MAX_RETRIES + 1, 1)
    assert result.discard_reasons == ("invalid description",)
    assert client.calls[1]["messages"][2]["content"] == (
        "Some memories did not pass the checks:\nmemory 1: description is empty" + RETRY_TAIL
    )


def test_a_description_error_is_listed_with_the_other_rules_of_the_same_memory():
    client = FakeClient(
        [
            {
                "memories": [
                    {"title": "Ana.", "description": "will", "excerpts": ["inventado"]},
                    {"title": "Bia.", "description": "", "excerpts": ["Bia continua em Recife"]},
                ]
            },
            reply(GOOD_1),
        ]
    )

    extract(client, TEXT)

    assert client.calls[1]["messages"][2]["content"] == (
        "Some memories did not pass the checks:\n"
        "memory 1: excerpts 1 are not exact copies; description has words that are not in the "
        "excerpts or the title\n"
        "memory 2: description is empty" + RETRY_TAIL
    )


def test_discard_reasons_are_distinct_and_sorted():
    final = reply(("x" * 301, ["Recife"]), ("Bia.", []), BAD_1, ("Y." * 200, ["Recife"]))
    client = FakeClient([final] * 3)

    result = extract(client, TEXT)

    assert result.discarded == 4
    assert result.discard_reasons == ("excerpts not literal", "invalid title", "no excerpts")


def test_a_persistent_foreign_word_in_the_description_is_saved_marked_as_paraphrase():
    """D-E8-15: a paráfrase pede nova tentativa, mas persistindo a `memory` nunca é descartada."""
    client = FakeClient([reply_described("will")] * 3)

    result = extract(client, TEXT)

    assert result.memories == (
        ("Ana moved to Santos.", "will", ("decidiu se mudar para Santos",), True),
    )
    assert (result.calls, result.discarded, result.discard_reasons) == (MAX_RETRIES + 1, 0, ())
    for retry in (1, 2):
        assert client.calls[retry]["messages"][-1]["content"] == (
            "Some memories did not pass the checks:\n"
            "memory 1: description has words that are not in the excerpts or the title" + RETRY_TAIL
        )


def test_a_paraphrase_fixed_by_the_second_retry_is_not_marked():
    client = FakeClient(
        [reply_described("will"), reply_described("will"), reply_described("Ana moved Santos")]
    )

    result = extract(client, TEXT)

    assert result.memories[0][1:] == ("Ana moved Santos", ("decidiu se mudar para Santos",), False)
    assert (result.calls, result.discarded) == (3, 0)


def test_a_marked_memory_does_not_stop_the_discard_of_a_refused_one():
    marked = {"title": GOOD_1[0], "description": "will", "excerpts": GOOD_1[1]}
    bad = {"title": "Bad.", "description": "Bad inventado", "excerpts": ["inventado"]}
    good = {"title": GOOD_2[0], "description": " ".join(GOOD_2[1]), "excerpts": GOOD_2[1]}
    client = FakeClient([{"memories": [marked, bad, good]}] * 3)

    result = extract(client, TEXT)

    assert [(title, mark) for title, _, _, mark in result.memories] == [
        (GOOD_1[0], True),
        (GOOD_2[0], False),
    ]
    assert (result.calls, result.discarded) == (3, 1)
    assert result.discard_reasons == ("excerpts not literal",)
    assert client.calls[1]["messages"][2]["content"] == (
        "Some memories did not pass the checks:\n"
        "memory 1: description has words that are not in the excerpts or the title\n"
        "memory 2: excerpts 1 are not exact copies" + RETRY_TAIL
    )


def test_equal_titles_become_one_memory():
    client = FakeClient([reply(GOOD_1, ("Ana moved to Santos.", ["Bia continua em Recife"]))])

    result = extract(client, TEXT)

    assert result.memories == (
        (
            "Ana moved to Santos.",
            "decidiu se mudar para Santos",
            ("decidiu se mudar para Santos", "Bia continua em Recife"),
            False,
        ),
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
