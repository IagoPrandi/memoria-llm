import unicodedata

import pytest

from llm_memory.storage import StorageError
from llm_memory.storage.filenames import (
    cut_utf16,
    file_name,
    file_name_with_id,
    matches_title,
    normalize_title,
    replace_forbidden,
    stem,
    utf16_length,
)

FORBIDDEN = list('<>:"/\\|?*')
EMOJI = "\U0001f600"  # fora do plano basico: 2 unidades UTF-16
E_ACUTE = "\u00e9"
SENTINEL = "sentinel-title-must-not-appear-in-errors"


# ---------------------------------------------------------------- caracteres proibidos


@pytest.mark.parametrize("character", FORBIDDEN)
def test_each_forbidden_character_becomes_an_underscore(character):
    assert stem(f"Ana{character}Santos") == "ana_santos"


def test_all_forbidden_characters_together_become_underscores():
    assert stem('<>:"/\\|?*') == "_" * 9


@pytest.mark.parametrize("character", FORBIDDEN)
def test_a_name_built_from_each_forbidden_character_can_be_created_on_disk(tmp_path, character):
    name = file_name(f"Ana{character}Santos")

    (tmp_path / name).write_bytes(b"x")

    assert [entry.name for entry in tmp_path.iterdir()] == ["ana_santos.md"]


@pytest.mark.parametrize(
    "code_point", [*range(0x00, 0x20), 0x7F, *range(0x80, 0xA0)], ids=lambda c: f"U+{c:04X}"
)
def test_replace_forbidden_turns_every_control_character_into_an_underscore(code_point):
    assert replace_forbidden(f"a{chr(code_point)}b") == "a_b"


def test_replace_forbidden_keeps_every_other_character():
    text = f"Ana lives (in) Santos - caf{E_ACUTE}, #1 [ok] {{ok}} 'x' 100% \u65e5\u672c {EMOJI}."

    assert replace_forbidden(text) == text


@pytest.mark.parametrize("character", ["\x00", "\x01", "\t", "\x1b", "\x1f", "\x7f", "\x9f"])
def test_title_with_a_control_character_is_refused(character):
    with pytest.raises(StorageError, match="control character"):
        stem(f"Ana{character}Santos")


@pytest.mark.parametrize(
    "line_break",
    ["\n", "\r", "\r\n", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"],
    ids=lambda text: "+".join(f"U+{ord(c):04X}" for c in text),
)
def test_title_with_a_line_break_is_refused(line_break):
    with pytest.raises(StorageError, match="line break"):
        stem(f"Ana lives{line_break}in Santos")


def test_title_with_a_trailing_line_break_is_refused():
    with pytest.raises(StorageError, match="line break"):
        stem("Ana lives in Santos\n")


def test_title_with_a_lone_surrogate_is_refused():
    with pytest.raises(StorageError, match="lone surrogate"):
        stem("Ana\ud800Santos")


def test_error_messages_never_repeat_the_title():
    titles = [f"{SENTINEL}\x01", f"{SENTINEL}\n", f"{SENTINEL}\ud800", SENTINEL * 20]
    for title in titles:
        with pytest.raises(StorageError) as raised:
            stem(title)
        assert SENTINEL not in str(raised.value)


# ---------------------------------------------------------------- ponto e espaco no fim


def test_title_ending_with_a_dot_keeps_the_dot_and_the_name_is_valid_on_disk(tmp_path):
    name = file_name("Ana lives in Santos.")

    assert name == "ana-lives-in-santos..md"
    (tmp_path / name).write_bytes(b"x")
    assert [entry.name for entry in tmp_path.iterdir()] == [name]


def test_title_ending_with_a_space_ends_with_a_dash_and_the_name_is_valid_on_disk(tmp_path):
    name = file_name("Ana lives in Santos ")

    assert name == "ana-lives-in-santos-.md"
    (tmp_path / name).write_bytes(b"x")
    assert [entry.name for entry in tmp_path.iterdir()] == [name]


def test_title_with_only_dots_keeps_them():
    assert stem("...") == "..."
    assert file_name("...") == "....md"


def test_title_with_leading_inner_and_trailing_spaces_gets_one_dash_per_space():
    assert stem("  Ana   lives ") == "--ana---lives-"


# ---------------------------------------------------------------- vazio e comprimento


@pytest.mark.parametrize("title", ["", " ", "   ", "\u00a0", "\u3000", " \u00a0 "])
def test_empty_or_whitespace_only_title_is_refused(title):
    with pytest.raises(StorageError, match="empty or has only whitespace"):
        stem(title)


def test_title_with_300_characters_is_accepted():
    assert normalize_title("a" * 300) == "a" * 300


def test_title_with_more_than_300_characters_is_refused():
    with pytest.raises(StorageError, match="301 characters"):
        stem("a" * 301)


def test_title_length_counts_characters_after_nfc():
    composed = E_ACUTE * 300  # 300 caracteres em NFC e 600 em NFD
    decomposed = unicodedata.normalize("NFD", composed)

    assert len(decomposed) == 600
    assert normalize_title(decomposed) == composed
    with pytest.raises(StorageError, match="301 characters"):
        normalize_title(composed + E_ACUTE)


def test_title_with_300_characters_gives_a_cut_stem():
    assert stem("a" * 300) == "a" * 100


# ---------------------------------------------------------------- corte em UTF-16


def test_cut_keeps_100_characters_and_drops_the_rest():
    assert stem("a" * 150) == "a" * 100


def test_cut_leaves_99_and_100_characters_untouched():
    assert stem("a" * 99) == "a" * 99
    assert stem("a" * 100) == "a" * 100


def test_cut_counts_an_emoji_as_two_utf16_units():
    assert stem(EMOJI * 60) == EMOJI * 50
    assert utf16_length(EMOJI * 50) == 100


def test_cut_does_not_split_a_surrogate_pair():
    title = "a" * 99 + EMOJI + "b"  # o emoji ocuparia as unidades 100 e 101

    result = stem(title)

    assert result == "a" * 99
    assert utf16_length(result) == 99
    result.encode("utf-8")  # sem substituto isolado


def test_cut_keeps_a_surrogate_pair_that_fits_exactly():
    title = "a" * 98 + EMOJI + "bb"

    assert stem(title) == "a" * 98 + EMOJI
    assert utf16_length(stem(title)) == 100


def test_cut_never_exceeds_100_utf16_units_wherever_the_emoji_falls():
    for shift in range(0, 6):
        title = "a" * (96 + shift) + EMOJI * 4

        result = stem(title)

        assert utf16_length(result) <= 100
        result.encode("utf-8")


def test_cut_counts_u_ffff_as_one_unit_and_u_10000_as_two():
    assert utf16_length("\uffff") == 1
    assert utf16_length("\U00010000") == 2
    assert cut_utf16("\uffff" * 101, 100) == "\uffff" * 100
    assert cut_utf16("\U00010000" * 101, 100) == "\U00010000" * 50


def test_cut_utf16_with_a_text_that_fits_returns_it_unchanged():
    assert cut_utf16("abc", 3) == "abc"
    assert cut_utf16("", 0) == ""
    assert cut_utf16("abc", 2) == "ab"


def test_a_cut_that_ends_in_a_dash_keeps_the_dash_and_the_name_is_valid_on_disk(tmp_path):
    result = stem("a" * 99 + " b")

    assert result == "a" * 99 + "-"
    (tmp_path / (result + ".md")).write_bytes(b"x")


def test_cut_stem_still_gets_the_extension():
    assert file_name("a" * 150) == "a" * 100 + ".md"


# ---------------------------------------------------------------- NFC, caixa, reservados


def test_nfc_and_nfd_titles_give_the_same_stem_and_name():
    composed = "Jos\u00e9 lives in S\u00e3o Paulo"
    decomposed = unicodedata.normalize("NFD", composed)

    assert composed != decomposed
    assert stem(composed) == stem(decomposed)
    assert file_name(composed) == file_name(decomposed)
    assert file_name_with_id(composed, 7) == file_name_with_id(decomposed, 7)


def test_stem_is_in_nfc_form():
    decomposed = unicodedata.normalize("NFD", "caf\u00e9")

    assert stem(decomposed) == "caf\u00e9"
    assert unicodedata.is_normalized("NFC", stem(decomposed))


def test_normalize_title_returns_the_title_in_nfc():
    assert normalize_title("cafe\u0301") == "caf\u00e9"


def test_nfc_is_not_the_compatibility_normalization():
    for title, expected in (
        ("\ufb01nal", "\ufb01nal"),
        ("\u2460 item", "\u2460-item"),
        ("\uff21na", "\uff41na"),  # so a caixa muda (lower), nao a largura
    ):
        assert stem(title) == expected


def test_a_title_that_changes_length_with_nfc_is_cut_after_normalizing():
    decomposed = unicodedata.normalize("NFD", E_ACUTE * 150)  # 300 pontos de codigo em NFD

    assert stem(decomposed) == E_ACUTE * 100


def test_titles_that_differ_only_in_case_give_the_same_stem_and_name():
    # D-E1-13: o criterio literal vale; a criacao exclusiva (M1.4) resolve o conflito com ` (<id>)`.
    upper, lower, mixed = "Ana Lives In Santos", "ana lives in santos", "ANA lives IN Santos"

    assert stem(upper) == stem(lower) == stem(mixed) == "ana-lives-in-santos"
    assert file_name(upper) == file_name(lower) == "ana-lives-in-santos.md"


def test_stem_is_lowercase_for_accented_and_non_latin_letters():
    assert stem("\u00c9COLE \u00c0 S\u00c3O PAULO") == "\u00e9cole-\u00e0-s\u00e3o-paulo"
    assert stem("\u0391\u0392\u0393") == "\u03b1\u03b2\u03b3"


def test_stem_uses_lower_and_not_casefold():
    assert stem("Stra\u00dfe") == "stra\u00dfe"  # casefold daria "strasse"


def test_each_space_becomes_a_dash():
    assert stem("Ana lives in Santos") == "ana-lives-in-santos"
    assert stem("a  b") == "a--b"
    assert stem(" a ") == "-a-"


@pytest.mark.parametrize("space", ["\u00a0", "\u1680", "\u2003", "\u202f", "\u205f", "\u3000"])
def test_every_unicode_space_separator_becomes_a_dash(space):
    assert stem(f"Ana{space}Santos") == "ana-santos"


def test_a_zero_width_character_that_is_not_a_space_separator_is_kept():
    assert stem("Ana\u200bSantos") == "ana\u200bsantos"


def test_lower_that_changes_the_length_is_applied_before_the_cut():
    # "\u0130".lower() tem 2 pontos de codigo: o corte em 100 unidades vem depois do lower
    result = stem("\u0130" * 100)

    assert result == "i\u0307" * 50
    assert utf16_length(result) == 100


def test_a_suffixed_name_never_equals_the_natural_name_of_another_title(tmp_path):
    natural = file_name("a (57)")
    suffixed = file_name_with_id("a", 57)

    assert natural == "a-(57).md"
    assert suffixed == "a (57).md"
    (tmp_path / natural).write_bytes(b"1")
    (tmp_path / suffixed).write_bytes(b"2")
    assert sorted(entry.name for entry in tmp_path.iterdir()) == ["a (57).md", "a-(57).md"]


def test_no_stem_ever_contains_a_space():
    titles = ["a b", " a", "a ", "a\u00a0b", "a\u3000b", "a (57)", "a" * 99 + " b", "x" * 300]

    assert all(" " not in stem(title) for title in titles)


def test_titles_that_differ_only_in_replaced_characters_give_the_same_stem():
    # O nome nunca decide `collision`: so o `title` exato decide (5.5).
    assert stem("Ana: Santos?") == stem("Ana_ Santos_")


@pytest.mark.parametrize("reserved", ["CON", "con", "NUL", "AUX", "PRN", "COM1", "LPT9", "CON "])
def test_windows_reserved_names_get_no_special_treatment(tmp_path, reserved):
    name = file_name(reserved)

    assert name == reserved.lower().replace(" ", "-") + ".md"
    (tmp_path / name).write_bytes(b"conteudo")
    assert (tmp_path / name).read_bytes() == b"conteudo"


# ---------------------------------------------------------------- nome do arquivo


def test_file_name_is_the_stem_plus_md():
    assert file_name("Ana lives in Santos") == "ana-lives-in-santos.md"


def test_file_name_with_id_puts_the_id_between_parentheses_before_the_extension():
    assert file_name_with_id("Ana lives in Santos", 87) == "ana-lives-in-santos (87).md"


def test_file_name_with_id_cuts_the_stem_before_adding_the_id():
    assert file_name_with_id("a" * 150, 5) == "a" * 100 + " (5).md"


@pytest.mark.parametrize("memory_id", [0, -1, True, 1.0, "5", None])
def test_file_name_with_id_refuses_ids_that_are_not_positive_integers(memory_id):
    with pytest.raises(StorageError, match="positive integer"):
        file_name_with_id("Ana", memory_id)


def test_file_name_refuses_the_same_titles_as_stem():
    with pytest.raises(StorageError, match="empty"):
        file_name("")
    with pytest.raises(StorageError, match="empty"):
        file_name_with_id("  ", 1)


# ---------------------------------------------------------------- reconhecer o nome


def test_matches_title_accepts_the_plain_name():
    assert matches_title("ana-lives-in-santos.md", "Ana lives in Santos", 87)


def test_matches_title_accepts_the_name_with_the_id():
    assert matches_title("ana-lives-in-santos (87).md", "Ana lives in Santos", 87)


def test_matches_title_accepts_the_names_of_a_title_with_forbidden_characters_and_nfd():
    title = unicodedata.normalize("NFD", "Caf\u00e9: S\u00e3o Paulo?")

    assert matches_title("caf\u00e9_-s\u00e3o-paulo_.md", title, 3)
    assert matches_title("caf\u00e9_-s\u00e3o-paulo_ (3).md", title, 3)


@pytest.mark.parametrize(
    "name",
    [
        "other-title.md",
        "ana-lives-in-santos (88).md",
        "ana-lives-in-santos(87).md",
        "ana-lives-in-santos  (87).md",
        "ana-lives-in-santos-(87).md",
        "ana-lives-in-santos (87)",
        "ana-lives-in-santos.md.tmp",
        "ana-lives-in-santos.MD",
        "Ana-lives-in-santos.md",
        "ana lives in santos.md",
        "ana-lives-in-santos (087).md",
        "ana-lives-in-santos.txt",
        "",
    ],
)
def test_matches_title_refuses_other_names(name):
    assert not matches_title(name, "Ana lives in Santos", 87)


def test_matches_title_refuses_the_suffixed_name_of_another_title_that_looks_alike():
    assert not matches_title("a (57).md", "a (57)", 1)
    assert matches_title("a-(57).md", "a (57)", 1)
    assert matches_title("a (57).md", "a", 57)


def test_matches_title_with_an_invalid_title_is_a_storage_error():
    with pytest.raises(StorageError, match="empty"):
        matches_title("x.md", "", 1)


def test_matches_title_with_an_invalid_id_is_a_storage_error():
    with pytest.raises(StorageError, match="positive integer"):
        matches_title("x.md", "x", 0)
