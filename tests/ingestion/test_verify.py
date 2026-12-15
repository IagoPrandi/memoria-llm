"""Conferência literal (PRD E2, §5.5, M2.2.2): sem LLM; diz, por posição, o que falhou."""

import unicodedata

import pytest

from llm_memory.ingestion.verify import (
    DESCRIPTION_EMPTY,
    DESCRIPTION_FOREIGN_WORDS,
    MAX_TITLE_CHARS,
    Refusal,
    verify_memories,
)

TEXT = "Ana decidiu se mudar para Santos.\nBia continua em Recife, apesar do frio."
SENTINEL = "sentinel-text-must-not-appear"


def verify(text, drafts):
    """`drafts` dos testes: `(title, excerpts)`; a `description` é o `title` (sempre válida)."""
    return verify_memories(text, [(title, title, excerpts) for title, excerpts in drafts])


def refused(
    position: int, *, title_error=None, no_excerpts=False, bad=(), description_error=None
) -> Refusal:
    return Refusal(position, title_error, no_excerpts, tuple(bad), description_error)


def test_a_literal_excerpt_is_accepted():
    result = verify(TEXT, [("Ana moved to Santos.", ["decidiu se mudar para Santos"])])

    assert result.memories == (
        (
            "Ana moved to Santos.",
            "Ana moved to Santos.",
            ("decidiu se mudar para Santos",),
            False,
        ),
    )
    assert result.refusals == ()


def test_an_excerpt_may_span_a_line_break():
    result = verify(TEXT, [("Ana and Bia.", ["Santos.\nBia continua"])])

    assert result.refusals == ()


def test_a_paraphrase_is_refused_by_index():
    result = verify(TEXT, [("Ana moved.", ["decidiu se mudar", "Ana resolveu se mudar", "Recife"])])

    assert result.memories == ()
    assert result.refusals == (refused(1, bad=[2]),)


def test_a_change_of_case_or_spacing_is_not_literal():
    result = verify(TEXT, [("T.", ["ana decidiu"]), ("U.", ["Ana  decidiu"])])

    assert result.refusals == (refused(1, bad=[1]), refused(2, bad=[1]))


def test_an_empty_excerpt_is_refused_by_index():
    result = verify(TEXT, [("T.", ["Ana", "", "Bia"])])

    assert result.refusals == (refused(1, bad=[2]),)


def test_an_empty_excerpt_list_is_refused_as_no_excerpts():
    result = verify(TEXT, [("T.", [])])

    assert result.memories == ()
    assert result.refusals == (refused(1, no_excerpts=True),)


def test_an_nfd_excerpt_against_an_nfc_text_is_accepted_after_the_normalization():
    text = "Café com leite."
    excerpt = unicodedata.normalize("NFD", "Café")
    assert excerpt not in text

    result = verify(text, [("T.", [excerpt])])

    assert result.memories == (("T.", "T.", ("Café",), False),)  # devolvido em NFC
    assert result.refusals == ()


def test_the_title_is_returned_in_nfc():
    result = verify(TEXT, [(unicodedata.normalize("NFD", "Ação."), ["Ana"])])

    assert result.memories[0][0] == "Ação."


def test_repeated_excerpts_in_a_memory_are_reduced_to_one():
    result = verify(TEXT, [("T.", ["Ana", "Bia", "Ana", unicodedata.normalize("NFD", "Ana")])])

    assert result.memories == (("T.", "T.", ("Ana", "Bia"), False),)


def test_a_repeated_bad_excerpt_is_reported_at_each_index():
    result = verify(TEXT, [("T.", ["xx", "Ana", "xx"])])

    assert result.refusals == (refused(1, bad=[1, 3]),)


def test_equal_titles_become_one_memory_with_the_union_of_the_excerpts_in_order():
    result = verify(
        TEXT,
        [
            ("Same.", ["Ana", "Bia"]),
            ("Other.", ["Recife"]),
            ("Same.", ["Bia", "Santos", "Ana"]),
        ],
    )

    assert result.memories == (
        ("Same.", "Same.", ("Ana", "Bia", "Santos"), False),
        ("Other.", "Other.", ("Recife",), False),
    )
    assert result.refusals == ()


def test_equal_titles_keep_the_description_of_the_first():
    result = verify_memories(TEXT, [("Same.", "Ana", ["Ana"]), ("Same.", "Bia", ["Bia"])])

    assert result.memories == (("Same.", "Ana", ("Ana", "Bia"), False),)


def test_titles_equal_after_nfc_are_merged():
    result = verify(
        TEXT,
        [("Caf\u00e9.", ["Ana"]), (unicodedata.normalize("NFD", "Café."), ["Bia"])],
    )

    assert result.memories == (("Café.", "Café.", ("Ana", "Bia"), False),)


def test_titles_that_differ_only_in_case_are_not_merged():
    result = verify(TEXT, [("Same.", ["Ana"]), ("same.", ["Bia"])])

    assert [title for title, *_ in result.memories] == ["Same.", "same."]


def test_a_refused_memory_does_not_enter_the_union_and_the_others_are_kept():
    result = verify(
        TEXT,
        [("Same.", ["Ana"]), ("Same.", ["not in the text"]), ("Same.", ["Bia"])],
    )

    assert result.memories == (("Same.", "Same.", ("Ana", "Bia"), False),)
    assert result.refusals == (refused(2, bad=[1]),)


def test_refusals_come_by_position_and_do_not_move_the_accepted_ones():
    result = verify(
        TEXT,
        [
            ("A.", ["Ana"]),
            ("B.", ["nope"]),
            ("C.", []),
            ("D.", ["Bia"]),
            ("E.", ["Santos", "x", ""]),
        ],
    )

    assert [title for title, *_ in result.memories] == ["A.", "D."]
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
    result = verify(TEXT, [(title, ["Ana"])])

    assert result.memories == ()
    assert len(result.refusals) == 1
    assert result.refusals[0].position == 1
    assert message in result.refusals[0].title_error
    assert result.refusals[0].bad_excerpts == ()


def test_a_title_of_300_characters_is_accepted_and_of_301_is_refused():
    ok = verify(TEXT, [("a" * MAX_TITLE_CHARS, ["Ana"])])
    too_long = verify(TEXT, [("a" * (MAX_TITLE_CHARS + 1), ["Ana"])])

    assert MAX_TITLE_CHARS == 300
    assert ok.refusals == ()
    assert too_long.memories == ()
    assert "301 characters" in too_long.refusals[0].title_error
    assert "limit is 300" in too_long.refusals[0].title_error


def test_a_memory_with_a_bad_title_and_bad_excerpts_reports_both():
    result = verify(TEXT, [("", ["nope", "Ana"])])

    assert result.refusals[0].title_error is not None
    assert result.refusals[0].bad_excerpts == (1,)
    assert not result.refusals[0].no_excerpts


def test_no_memories_gives_an_empty_result():
    result = verify(TEXT, [])

    assert result.memories == ()
    assert result.refusals == ()


def test_refusals_do_not_repeat_titles_or_excerpts():
    result = verify(SENTINEL, [(SENTINEL + "\n", [SENTINEL + "x"])])

    assert SENTINEL not in repr(result.refusals)


def test_the_input_is_not_changed():
    drafts = [("Same.", "Ana", ["Ana", "Ana"]), ("Same.", "Bia", ["Bia"])]

    verify_memories(TEXT, drafts)

    assert drafts == [("Same.", "Ana", ["Ana", "Ana"]), ("Same.", "Bia", ["Bia"])]


def described(
    description, *, title="Ana moved to Santos.", excerpts=("decidiu se mudar para Santos",)
):
    return verify_memories(TEXT, [(title, description, list(excerpts))])


@pytest.mark.parametrize(
    "description",
    [
        "Ana decidiu mudar Santos",  # palavras dos excerpts e do title
        "ANA;DECIDIU;santos",  # maiúsculas e segmentos separados por ";"
        "Ana moved to Santos",  # palavras do title
    ],
)
def test_a_description_with_words_from_the_excerpts_or_the_title_is_accepted(description):
    result = described(description)

    assert result.refusals == ()
    assert result.memories[0][1] == description


def test_an_article_and_a_linking_verb_present_in_the_excerpts_are_accepted():
    text = "The cat is old."
    result = verify_memories(text, [("Luna is old.", "The cat is old", ["The cat is old"])])

    assert result.refusals == ()


def test_an_article_absent_from_the_excerpts_and_the_title_marks_the_paraphrase_like_any_word():
    result = verify_memories(TEXT, [("Ana moved.", "the Ana moved", ["Ana decidiu"])])

    assert result.refusals == ()
    assert result.memories == (("Ana moved.", "the Ana moved", ("Ana decidiu",), True),)
    assert result.paraphrased == (1,)


def test_a_word_outside_the_excerpts_and_the_title_is_accepted_marked_as_paraphrase():
    result = described("Ana moved Santos will")

    assert result.refusals == ()
    assert result.memories == (
        (
            "Ana moved to Santos.",
            "Ana moved Santos will",
            ("decidiu se mudar para Santos",),
            True,
        ),
    )
    assert result.paraphrased == (1,)


def test_a_description_without_foreign_words_is_not_marked():
    result = described("Ana decidiu mudar Santos")

    assert result.memories[0][3] is False
    assert result.paraphrased == ()


def test_a_word_from_the_rest_of_the_event_marks_the_paraphrase():
    result = described("Ana Recife", excerpts=["decidiu se mudar para Santos"])

    assert result.refusals == ()
    assert result.paraphrased == (1,)


def test_accented_words_are_compared_as_whole_words():
    text = "Ela mora em São Paulo."
    accepted = verify_memories(text, [("T.", "são Paulo", ["mora em São Paulo"])])
    refused_ = verify_memories(text, [("T.", "sao Paulo", ["mora em São Paulo"])])

    assert accepted.refusals == () and accepted.paraphrased == ()
    assert refused_.refusals == ()
    assert refused_.paraphrased == (1,)


@pytest.mark.parametrize("description", ["", "   ", ";;", " ; "])
def test_an_empty_description_is_refused(description):
    result = described(description)

    assert result.memories == ()
    assert result.refusals == (refused(1, description_error=DESCRIPTION_EMPTY),)


def test_a_month_abbreviation_passes_when_the_month_is_written_in_full():
    text = "Em January de 2020 Ana mudou."
    result = verify_memories(text, [("Ana moved.", "jan 2020;Ana moved", ["January de 2020"])])

    assert result.refusals == ()


def test_a_month_abbreviation_without_the_month_in_full_marks_the_paraphrase():
    text = "Em January de 2020 Ana mudou."
    result = verify_memories(text, [("Ana moved.", "jan 2020;Ana moved", ["de 2020 Ana mudou"])])

    assert result.refusals == ()
    assert result.paraphrased == (1,)


def test_an_abbreviation_of_another_month_marks_the_paraphrase():
    text = "Em January de 2020 Ana mudou."
    result = verify_memories(text, [("Ana moved.", "feb 2020", ["January de 2020"])])

    assert result.refusals == ()
    assert result.paraphrased == (1,)


@pytest.mark.parametrize(
    ("description", "excerpt", "paraphrased"),
    [
        ("15 feb", "February 15th", ()),
        ("1 feb;2 feb;3 feb", "February 1st, 2nd and 3rd", ()),
        ("16 feb", "February 15th", (1,)),
    ],
)
def test_a_number_passes_only_when_the_excerpt_has_it_with_an_english_ordinal_suffix(
    description, excerpt, paraphrased
):
    text = f"I ran on {excerpt} for a jog."
    result = verify_memories(text, [("Ana ran.", description, [excerpt])])

    assert result.refusals == ()
    assert result.paraphrased == paraphrased


def test_the_description_is_refused_together_with_the_excerpts_and_does_not_repeat_text():
    result = verify_memories(SENTINEL, [(SENTINEL, SENTINEL + " other", [SENTINEL + "x"])])

    assert result.refusals == (refused(1, bad=[1], description_error=DESCRIPTION_FOREIGN_WORDS),)
    assert SENTINEL not in repr(result.refusals)


def test_equal_titles_keep_the_paraphrase_mark_of_the_description_that_stays():
    first_clean = verify_memories(
        TEXT, [("Same.", "Ana", ["Ana"]), ("Same.", "bad words", ["Bia"])]
    )
    first_marked = verify_memories(
        TEXT, [("Same.", "bad words", ["Ana"]), ("Same.", "Bia", ["Bia"])]
    )

    assert first_clean.memories == (("Same.", "Ana", ("Ana", "Bia"), False),)
    assert first_clean.paraphrased == ()
    assert first_marked.memories == (("Same.", "bad words", ("Ana", "Bia"), True),)
    assert first_marked.paraphrased == (1,)
    assert first_marked.refusals == ()


def test_paraphrased_lists_only_accepted_memories_by_their_position():
    result = verify_memories(
        TEXT,
        [
            ("A.", "Ana", ["Ana"]),
            ("B.", "other words", ["Bia"]),
            ("C.", "more words", ["nope"]),
            ("D.", "", ["Santos"]),
            ("E.", "more words", ["Santos"]),
        ],
    )

    assert [title for title, *_ in result.memories] == ["A.", "B.", "E."]
    assert [mark for *_, mark in result.memories] == [False, True, True]
    assert result.paraphrased == (2, 5)
    assert result.refusals == (
        refused(3, bad=[1], description_error=DESCRIPTION_FOREIGN_WORDS),
        refused(4, description_error=DESCRIPTION_EMPTY),
    )
