"""Conferência literal (PRD E2, §5.5, M2.2.2): sem LLM; diz, por posição, o que falhou."""

import unicodedata

import pytest

from llm_memory.ingestion.verify import MAX_TITLE_CHARS, Refusal, verify_memories

TEXT = "Ana decidiu se mudar para Santos.\nBia continua em Recife, apesar do frio."
SENTINEL = "sentinel-text-must-not-appear"


def refused(position: int, *, title_error=None, no_excerpts=False, bad=()) -> Refusal:
    return Refusal(position, title_error, no_excerpts, tuple(bad))


def test_a_literal_excerpt_is_accepted():
    result = verify_memories(TEXT, [("Ana moved to Santos.", ["decidiu se mudar para Santos"])])

    assert result.memories == (("Ana moved to Santos.", ("decidiu se mudar para Santos",)),)
    assert result.refusals == ()


def test_an_excerpt_may_span_a_line_break():
    result = verify_memories(TEXT, [("Ana and Bia.", ["Santos.\nBia continua"])])

    assert result.refusals == ()


def test_a_paraphrase_is_refused_by_index():
    result = verify_memories(
        TEXT, [("Ana moved.", ["decidiu se mudar", "Ana resolveu se mudar", "Recife"])]
    )

    assert result.memories == ()
    assert result.refusals == (refused(1, bad=[2]),)


def test_a_change_of_case_or_spacing_is_not_literal():
    result = verify_memories(TEXT, [("T.", ["ana decidiu"]), ("U.", ["Ana  decidiu"])])

    assert result.refusals == (refused(1, bad=[1]), refused(2, bad=[1]))


def test_an_empty_excerpt_is_refused_by_index():
    result = verify_memories(TEXT, [("T.", ["Ana", "", "Bia"])])

    assert result.refusals == (refused(1, bad=[2]),)


def test_an_empty_excerpt_list_is_refused_as_no_excerpts():
    result = verify_memories(TEXT, [("T.", [])])

    assert result.memories == ()
    assert result.refusals == (refused(1, no_excerpts=True),)


def test_an_nfd_excerpt_against_an_nfc_text_is_accepted_after_the_normalization():
    text = "Café com leite."
    excerpt = unicodedata.normalize("NFD", "Café")
    assert excerpt not in text

    result = verify_memories(text, [("T.", [excerpt])])

    assert result.memories == (("T.", ("Café",)),)  # devolvido em NFC
    assert result.refusals == ()


def test_the_title_is_returned_in_nfc():
    result = verify_memories(TEXT, [(unicodedata.normalize("NFD", "Ação."), ["Ana"])])

    assert result.memories[0][0] == "Ação."


def test_repeated_excerpts_in_a_memory_are_reduced_to_one():
    result = verify_memories(
        TEXT, [("T.", ["Ana", "Bia", "Ana", unicodedata.normalize("NFD", "Ana")])]
    )

    assert result.memories == (("T.", ("Ana", "Bia")),)


def test_a_repeated_bad_excerpt_is_reported_at_each_index():
    result = verify_memories(TEXT, [("T.", ["xx", "Ana", "xx"])])

    assert result.refusals == (refused(1, bad=[1, 3]),)


def test_equal_titles_become_one_memory_with_the_union_of_the_excerpts_in_order():
    result = verify_memories(
        TEXT,
        [
            ("Same.", ["Ana", "Bia"]),
            ("Other.", ["Recife"]),
            ("Same.", ["Bia", "Santos", "Ana"]),
        ],
    )

    assert result.memories == (("Same.", ("Ana", "Bia", "Santos")), ("Other.", ("Recife",)))
    assert result.refusals == ()


def test_titles_equal_after_nfc_are_merged():
    result = verify_memories(
        TEXT,
        [("Caf\u00e9.", ["Ana"]), (unicodedata.normalize("NFD", "Café."), ["Bia"])],
    )

    assert result.memories == (("Café.", ("Ana", "Bia")),)


def test_titles_that_differ_only_in_case_are_not_merged():
    result = verify_memories(TEXT, [("Same.", ["Ana"]), ("same.", ["Bia"])])

    assert [title for title, _ in result.memories] == ["Same.", "same."]


def test_a_refused_memory_does_not_enter_the_union_and_the_others_are_kept():
    result = verify_memories(
        TEXT,
        [("Same.", ["Ana"]), ("Same.", ["not in the text"]), ("Same.", ["Bia"])],
    )

    assert result.memories == (("Same.", ("Ana", "Bia")),)
    assert result.refusals == (refused(2, bad=[1]),)


def test_refusals_come_by_position_and_do_not_move_the_accepted_ones():
    result = verify_memories(
        TEXT,
        [
            ("A.", ["Ana"]),
            ("B.", ["nope"]),
            ("C.", []),
            ("D.", ["Bia"]),
            ("E.", ["Santos", "x", ""]),
        ],
    )

    assert [title for title, _ in result.memories] == ["A.", "D."]
    assert result.refusals == (
        refused(2, bad=[1]),
        refused(3, no_excerpts=True),
        refused(5, bad=[2, 3]),
    )


@pytest.mark.parametrize(
    ("title", "message"),
    [
        ("", "title is empty"),
        ("   ", "title is empty"),
        ("a\nb", "title contains a line break"),
        ("a\x00b", "title contains a control character"),
        ("a\ud800", "title contains a lone surrogate"),
    ],
)
def test_an_invalid_title_is_refused_with_the_rule(title, message):
    result = verify_memories(TEXT, [(title, ["Ana"])])

    assert result.memories == ()
    assert len(result.refusals) == 1
    assert result.refusals[0].position == 1
    assert message in result.refusals[0].title_error
    assert result.refusals[0].bad_excerpts == ()


def test_a_title_of_300_characters_is_accepted_and_of_301_is_refused():
    ok = verify_memories(TEXT, [("a" * MAX_TITLE_CHARS, ["Ana"])])
    too_long = verify_memories(TEXT, [("a" * (MAX_TITLE_CHARS + 1), ["Ana"])])

    assert MAX_TITLE_CHARS == 300
    assert ok.refusals == ()
    assert too_long.memories == ()
    assert "301 characters" in too_long.refusals[0].title_error
    assert "limit is 300" in too_long.refusals[0].title_error


def test_a_memory_with_a_bad_title_and_bad_excerpts_reports_both():
    result = verify_memories(TEXT, [("", ["nope", "Ana"])])

    assert result.refusals[0].title_error is not None
    assert result.refusals[0].bad_excerpts == (1,)
    assert not result.refusals[0].no_excerpts


def test_no_memories_gives_an_empty_result():
    result = verify_memories(TEXT, [])

    assert result.memories == ()
    assert result.refusals == ()


def test_refusals_do_not_repeat_titles_or_excerpts():
    result = verify_memories(SENTINEL, [(SENTINEL + "\n", [SENTINEL + "x"])])

    assert SENTINEL not in repr(result.refusals)


def test_the_input_is_not_changed():
    drafts = [("Same.", ["Ana", "Ana"]), ("Same.", ["Bia"])]

    verify_memories(TEXT, drafts)

    assert drafts == [("Same.", ["Ana", "Ana"]), ("Same.", ["Bia"])]
