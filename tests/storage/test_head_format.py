import dataclasses
import unicodedata

import pytest

from llm_memory.storage import Database, Head, Layout, StorageError, Trigger
from llm_memory.storage.head_format import parse, parse_bytes, render, render_body

NAME = "Ana lives in Santos.md"
SENTINEL = "sentinel-text-must-not-appear-in-errors"
EMOJI = "\U0001f600"

FULL_TEXT = (
    "---\n"
    "id: 87\n"
    "title: Ana lives in Santos.\n"
    "previous: 42\n"
    "linked_by: ingestion\n"
    "collides_with: 55\n"
    "events: [31, 58]\n"
    "consolidated: true\n"
    "---\n"
    "## Event 31\n"
    "- Ana was tired of the city\n"
    "- decided to move to Santos\n"
    "## Event 58\n"
    "- she sold the flat\n"
)

TRIGGERS = (
    Trigger(31, ("Ana was tired of the city", "decided to move to Santos")),
    Trigger(58, ("she sold the flat",)),
)

MINIMAL = ("id: 5", "title: Plain title", "events: [1]", "consolidated: false")
FULL_HEADER = (
    "id: 5",
    "title: Plain title",
    "previous: 3",
    "linked_by: read",
    "collides_with: 9",
    "events: [1]",
    "consolidated: false",
)


def make_head(**changes) -> Head:
    fields = {
        "id": 87,
        "title": "Ana lives in Santos.",
        "previous": 42,
        "linked_by": "ingestion",
        "collides_with": 55,
        "events": (31, 58),
        "consolidated": True,
    }
    fields.update(changes)
    return Head(**fields)


def plain_head(**changes) -> Head:
    return make_head(previous=None, linked_by=None, collides_with=None, **changes)


def header_lines(text: str) -> list[str]:
    lines = text.split("\n")
    return lines[1 : lines.index("---", 1)]


def with_header(*lines: str, body: str = "## Event 1\n- a\n") -> str:
    return "---\n" + "".join(f"{line}\n" for line in lines) + "---\n" + body


# ---------------------------------------------------------------- Head


def test_head_is_immutable():
    head = make_head()

    with pytest.raises(dataclasses.FrozenInstanceError):
        head.title = "Other"


def test_head_accepts_a_head_without_the_optional_fields():
    head = plain_head()

    assert (head.previous, head.linked_by, head.collides_with) == (None, None, None)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"id": 0}, "id must be a positive integer"),
        ({"id": -3}, "id must be a positive integer"),
        ({"id": True}, "id must be a positive integer"),
        ({"id": "87"}, "id must be a positive integer"),
        ({"title": ""}, "empty"),
        ({"title": "Two\nlines"}, "line break"),
        ({"title": "a" * 301}, "301 characters"),
        ({"title": unicodedata.normalize("NFD", "caf\u00e9")}, "not in NFC"),
        ({"previous": None}, "both set or both unset"),
        ({"linked_by": None}, "both set or both unset"),
        ({"previous": 0}, "previous must be a positive integer"),
        ({"linked_by": "manual"}, "linked_by must be one of"),
        ({"collides_with": 0}, "collides_with must be a positive integer"),
        ({"collides_with": True}, "collides_with must be a positive integer"),
        ({"events": ()}, "non-empty tuple"),
        ({"events": [31, 58]}, "non-empty tuple"),
        ({"events": (31, 0)}, "events must be a positive integer"),
        ({"events": (58, 31)}, "strictly ascending"),
        ({"events": (31, 31)}, "strictly ascending"),
        ({"consolidated": 1}, "true or false"),
        ({"consolidated": None}, "true or false"),
    ],
)
def test_head_refuses_invalid_fields(changes, message):
    with pytest.raises(StorageError, match=message):
        make_head(**changes)


def test_head_accepts_every_linked_by_value():
    for value in ("ingestion", "read", "periodic"):
        assert make_head(linked_by=value).linked_by == value


# ---------------------------------------------------------------- render


def test_render_writes_every_field_in_the_fixed_order():
    assert render(make_head(), TRIGGERS) == FULL_TEXT


def test_render_without_the_optional_fields_omits_their_lines():
    text = render(plain_head(), TRIGGERS)

    assert header_lines(text) == [
        "id: 87",
        "title: Ana lives in Santos.",
        "events: [31, 58]",
        "consolidated: true",
    ]


def test_render_with_previous_and_linked_by_but_without_collides_with():
    text = render(make_head(collides_with=None), TRIGGERS)

    assert header_lines(text) == [
        "id: 87",
        "title: Ana lives in Santos.",
        "previous: 42",
        "linked_by: ingestion",
        "events: [31, 58]",
        "consolidated: true",
    ]


def test_render_with_only_collides_with():
    text = render(make_head(previous=None, linked_by=None), TRIGGERS)

    assert header_lines(text) == [
        "id: 87",
        "title: Ana lives in Santos.",
        "collides_with: 55",
        "events: [31, 58]",
        "consolidated: true",
    ]


def test_render_writes_consolidated_false():
    text = render(make_head(consolidated=False), TRIGGERS)

    assert "consolidated: false\n" in text
    assert "consolidated: true" not in text


def test_render_writes_the_events_in_ascending_order_separated_by_comma_and_space():
    triggers = [Trigger(3, ("a",)), Trigger(10, ("b",)), Trigger(200, ("c",))]

    text = render(plain_head(events=(3, 10, 200)), triggers)

    assert "events: [3, 10, 200]\n" in text
    assert text.index("## Event 3\n") < text.index("## Event 10\n") < text.index("## Event 200\n")


def test_render_with_a_single_event():
    text = render(plain_head(events=(7,)), [Trigger(7, ("only",))])

    assert "events: [7]\n" in text


def test_render_ends_with_one_newline_and_has_no_bom_and_no_carriage_return():
    text = render(make_head(), TRIGGERS)

    assert text.endswith("\n")
    assert not text.endswith("\n\n")
    assert not text.startswith("\ufeff")
    assert "\r" not in text
    assert text.startswith("---\n")


def test_render_encodes_to_utf8_without_bom():
    head = make_head(title="Jos\u00e9 lives in S\u00e3o Paulo " + EMOJI)
    triggers = [Trigger(31, ("caf\u00e9",)), Trigger(58, ("\u65e5\u672c\u8a9e",))]

    data = render(head, triggers).encode("utf-8")

    assert not data.startswith(b"\xef\xbb\xbf")
    assert data.startswith(b"---\n")
    assert b"\r" not in data


def test_render_refuses_triggers_whose_events_differ_from_the_head():
    with pytest.raises(StorageError, match=r"events \[31, 58\] do not match.*\[31\]"):
        render(make_head(), [Trigger(31, ("a",))])


def test_render_refuses_triggers_with_an_extra_event():
    with pytest.raises(StorageError, match="do not match"):
        render(make_head(), [*TRIGGERS, Trigger(99, ("a",))])


def test_render_refuses_triggers_in_a_different_order_instead_of_adjusting_them():
    with pytest.raises(StorageError, match="do not match"):
        render(make_head(), [TRIGGERS[1], TRIGGERS[0]])


def test_render_refuses_triggers_with_other_event_ids():
    with pytest.raises(StorageError, match="do not match"):
        render(make_head(), [Trigger(31, ("a",)), Trigger(59, ("b",))])


def test_render_refuses_an_empty_list_of_triggers():
    with pytest.raises(StorageError, match="do not match"):
        render(make_head(), [])


# ---------------------------------------------------------------- corpo gerado


def test_body_has_a_section_per_event_and_an_item_per_excerpt():
    assert render_body(TRIGGERS) == (
        "## Event 31\n"
        "- Ana was tired of the city\n"
        "- decided to move to Santos\n"
        "## Event 58\n"
        "- she sold the flat\n"
    )


def test_body_continuation_lines_are_indented_with_two_spaces():
    body = render_body([Trigger(4, ("first line\nsecond line\n\nfourth line", "next item"))])

    assert body == "## Event 4\n- first line\n  second line\n  \n  fourth line\n- next item\n"


def test_body_of_an_excerpt_that_looks_like_markup_stays_inside_its_item():
    body = render_body([Trigger(4, ("## Event 9\n- not an item\n---",)), Trigger(5, ("x",))])

    assert body == "## Event 4\n- ## Event 9\n  - not an item\n  ---\n## Event 5\n- x\n"


def test_body_of_an_event_without_excerpts_is_only_its_heading():
    assert render_body([Trigger(4, ()), Trigger(5, ("x",))]) == "## Event 4\n## Event 5\n- x\n"


def test_body_of_an_empty_excerpt_is_an_empty_item():
    assert render_body([Trigger(4, ("",))]) == "## Event 4\n- \n"


def test_body_keeps_unicode_text_as_is():
    body = render_body([Trigger(4, ("caf\u00e9 \u65e5\u672c " + EMOJI,))])

    assert body == "## Event 4\n- caf\u00e9 \u65e5\u672c " + EMOJI + "\n"


def test_body_without_triggers_is_empty():
    assert render_body([]) == ""


def test_body_is_regenerated_with_the_same_text_for_the_same_triggers():
    first = render_body(TRIGGERS)
    second = render_body(list(TRIGGERS))
    from_render = render(make_head(), TRIGGERS)

    assert first == second
    assert from_render.endswith(first)
    assert parse(from_render, NAME)[1] == first


def test_body_changes_when_a_trigger_changes():
    changed = [TRIGGERS[0], Trigger(58, ("she kept the flat",))]

    assert render_body(changed) != render_body(TRIGGERS)


def test_body_is_regenerated_from_the_triggers_stored_in_the_database(tmp_path):
    with Database.open(Layout(tmp_path / "dados"), write=True) as db:
        first = db.add_event("first event text", None, None, "2026-12-13T10:00:00Z")
        second = db.add_event("second event text", None, None, "2026-12-13T10:00:01Z")
        stored = [
            Trigger(first, ("Ana was tired\nof the city", "caf\u00e9")),
            Trigger(second, ("she sold the flat",)),
        ]
        memory_id = db.create_memory_record("Ana lives in Santos.", stored)
        loaded = db.triggers_of(memory_id)

    head = Head(memory_id, "Ana lives in Santos.", None, None, None, (first, second), False)
    text = render(head, loaded)

    assert loaded == stored
    assert parse(text, NAME) == (head, render_body(stored))


@pytest.mark.parametrize(
    ("excerpt", "message"),
    [
        ("line\r\nbreak", "carriage return"),
        ("lone\rcarriage", "carriage return"),
        ("lone \ud800 surrogate", "lone surrogate"),
        (42, "must be text"),
    ],
)
def test_body_refuses_excerpts_that_do_not_fit_the_format(excerpt, message):
    with pytest.raises(StorageError, match=message):
        render_body([Trigger(4, (excerpt,))])


def test_body_errors_name_the_event_and_never_repeat_the_excerpt():
    with pytest.raises(StorageError) as raised:
        render_body([Trigger(4, (f"{SENTINEL}\r",))])

    assert "event 4" in str(raised.value)
    assert SENTINEL not in str(raised.value)


# ---------------------------------------------------------------- ida e volta


@pytest.mark.parametrize(
    "head",
    [
        make_head(),
        plain_head(),
        make_head(collides_with=None),
        make_head(previous=None, linked_by=None),
        make_head(consolidated=False),
        make_head(linked_by="read"),
        make_head(linked_by="periodic"),
        plain_head(events=(31,)),
    ],
    ids=[
        "all-fields",
        "no-optional-fields",
        "previous-and-linked-by",
        "only-collides-with",
        "not-consolidated",
        "linked-by-read",
        "linked-by-periodic",
        "single-event",
    ],
)
def test_render_followed_by_parse_returns_the_same_head(head):
    triggers = [Trigger(event_id, (f"excerpt {event_id}",)) for event_id in head.events]

    text = render(head, triggers)
    parsed, body = parse(text, NAME)

    assert parsed == head
    assert body == render_body(triggers)
    assert render(parsed, triggers) == text


def test_render_followed_by_parse_keeps_a_title_with_colons_and_spaces():
    head = plain_head(title="  Note: a thing: with colons: and a trailing space  ")

    parsed, _ = parse(render(head, TRIGGERS), NAME)

    assert parsed.title == head.title


def test_render_followed_by_parse_keeps_unicode_titles():
    head = plain_head(title="Jos\u00e9 mora em S\u00e3o Paulo " + EMOJI + " \u65e5\u672c")

    assert parse(render(head, TRIGGERS), NAME)[0] == head


def test_render_followed_by_parse_with_large_ids():
    head = Head(2**40, "Big ids", 2**40 - 1, "read", 2**41, (2**33, 2**34), True)
    triggers = [Trigger(2**33, ("a",)), Trigger(2**34, ("b",))]

    assert parse(render(head, triggers), NAME)[0] == head


def test_parse_bytes_reads_what_render_wrote():
    head = make_head(title="Jos\u00e9 " + EMOJI)
    data = render(head, TRIGGERS).encode("utf-8")

    parsed, body = parse_bytes(data, NAME)

    assert parsed == head
    assert body == render_body(TRIGGERS)


# ---------------------------------------------------------------- title


def test_parse_title_is_everything_after_title_colon_space_to_the_end_of_the_line():
    text = with_header("id: 5", "title: Note: this: is the title: really", *MINIMAL[2:])

    assert parse(text, NAME)[0].title == "Note: this: is the title: really"


def test_parse_keeps_leading_and_trailing_spaces_of_the_title():
    text = with_header("id: 5", "title:   spaced title  ", *MINIMAL[2:])

    assert parse(text, NAME)[0].title == "  spaced title  "


def test_parse_title_that_looks_like_another_field_stays_a_title():
    text = with_header("id: 5", "title: id: 9", *MINIMAL[2:])

    head = parse(text, NAME)[0]

    assert (head.id, head.title) == (5, "id: 9")


def test_parse_title_that_looks_like_a_fence_stays_a_title():
    text = with_header("id: 5", "title: ---", *MINIMAL[2:])

    assert parse(text, NAME)[0].title == "---"


@pytest.mark.parametrize(
    ("title_line", "message"),
    [
        ("title: ", "empty"),
        ("title:    ", "empty"),
        ("title: a" + "b" * 300, "characters"),
        ("title: nul\x00l", "control character"),
        ("title: " + unicodedata.normalize("NFD", "caf\u00e9"), "not in NFC"),
    ],
)
def test_parse_refuses_a_value_that_cannot_be_a_title(title_line, message):
    text = with_header("id: 5", title_line, *MINIMAL[2:])

    with pytest.raises(StorageError, match=message):
        parse(text, NAME)


def test_parse_refuses_a_title_line_without_the_space_after_the_colon():
    text = with_header("id: 5", "title:Plain", *MINIMAL[2:])

    with pytest.raises(StorageError, match="line 3 is not a known field"):
        parse(text, NAME)


# ---------------------------------------------------------------- campos


@pytest.mark.parametrize("repeated", FULL_HEADER)
def test_parse_refuses_a_repeated_field(repeated):
    header = list(FULL_HEADER)
    header.insert(header.index(repeated) + 1, repeated)
    field = repeated.split(":")[0]

    with pytest.raises(StorageError, match=f"field '{field}' is repeated"):
        parse(with_header(*header), NAME)


@pytest.mark.parametrize(
    "swapped",
    [
        ("title: Plain title", "id: 5", "events: [1]", "consolidated: false"),
        ("id: 5", "title: Plain title", "events: [1]", "consolidated: false", "collides_with: 9"),
        (
            "id: 5",
            "title: Plain title",
            "events: [1]",
            "previous: 3",
            "linked_by: read",
            "consolidated: false",
        ),
        (
            "id: 5",
            "title: Plain title",
            "linked_by: read",
            "previous: 3",
            "events: [1]",
            "consolidated: false",
        ),
        (
            "id: 5",
            "title: Plain title",
            "collides_with: 9",
            "previous: 3",
            "linked_by: read",
            "events: [1]",
            "consolidated: false",
        ),
        ("id: 5", "title: Plain title", "consolidated: false", "events: [1]"),
        ("id: 5", "events: [1]", "title: Plain title", "consolidated: false"),
    ],
)
def test_parse_refuses_fields_out_of_order(swapped):
    with pytest.raises(StorageError, match="is out of order"):
        parse(with_header(*swapped), NAME)


@pytest.mark.parametrize(
    "unknown",
    [
        "status: draft",
        "Id: 5",
        "ID: 5",
        "extra: 1",
        "id : 5",
        " id: 5",
        "id:5",
        "events",
        "just text",
        "",
        "# comment",
        "- list item",
    ],
)
def test_parse_refuses_an_unknown_or_malformed_line(unknown):
    text = with_header(*MINIMAL[:2], unknown, *MINIMAL[2:])

    with pytest.raises(StorageError, match="is not a known field"):
        parse(text, NAME)


def test_parse_refuses_an_unknown_field_at_the_start_and_at_the_end_of_the_header():
    with pytest.raises(StorageError, match="line 2 is not a known field"):
        parse(with_header("status: draft", *MINIMAL), NAME)
    with pytest.raises(StorageError, match="line 6 is not a known field"):
        parse(with_header(*MINIMAL, "status: draft"), NAME)


@pytest.mark.parametrize("missing", ["id", "title", "events", "consolidated"])
def test_parse_refuses_a_missing_required_field(missing):
    lines = [line for line in MINIMAL if not line.startswith(f"{missing}:")]

    with pytest.raises(StorageError, match=f"required field '{missing}' is missing"):
        parse(with_header(*lines), NAME)


def test_parse_accepts_the_header_with_only_the_required_fields():
    head, body = parse(with_header(*MINIMAL), NAME)

    assert head == Head(5, "Plain title", None, None, None, (1,), False)
    assert body == "## Event 1\n- a\n"


def test_parse_refuses_previous_without_linked_by_and_the_reverse():
    with pytest.raises(StorageError, match="both set or both unset"):
        parse(with_header(*MINIMAL[:2], "previous: 3", *MINIMAL[2:]), NAME)
    with pytest.raises(StorageError, match="both set or both unset"):
        parse(with_header(*MINIMAL[:2], "linked_by: read", *MINIMAL[2:]), NAME)


# ---------------------------------------------------------------- valores


@pytest.mark.parametrize(
    "line",
    [
        "id: 0",
        "id: 05",
        "id: -5",
        "id: +5",
        "id: 5 ",
        "id:  5",
        "id: five",
        "id: 5.0",
        "id: ",
        "id: \u0665",
        "id: 1\u0665",
        "id: 1_0",
    ],
)
def test_parse_refuses_a_malformed_id(line):
    text = with_header(line, *MINIMAL[1:])

    with pytest.raises(StorageError, match="field 'id' must be a positive integer"):
        parse(text, NAME)


@pytest.mark.parametrize(
    "line",
    [
        "events: []",
        "events: [ ]",
        "events: [1,2]",
        "events: [1 ,2]",
        "events: [1, 2,]",
        "events: [1, 2, ]",
        "events: [1,  2]",
        "events: 1",
        "events: (1, 2)",
        "events: [01]",
        "events: [0]",
        "events: [a]",
        "events: [1, 2] ",
        "events: [1, -2]",
        "events: ",
    ],
)
def test_parse_refuses_a_malformed_events_value(line):
    text = with_header(MINIMAL[0], MINIMAL[1], line, MINIMAL[3])

    with pytest.raises(StorageError, match="field 'events' must look like"):
        parse(text, NAME)


def test_parse_refuses_events_written_without_the_space_after_the_colon():
    text = with_header(MINIMAL[0], MINIMAL[1], "events:[1]", MINIMAL[3])

    with pytest.raises(StorageError, match="is not a known field"):
        parse(text, NAME)


def test_parse_refuses_events_that_are_not_ascending():
    for line in ("events: [58, 31]", "events: [31, 31]", "events: [1, 3, 2]"):
        text = with_header(MINIMAL[0], MINIMAL[1], line, MINIMAL[3])
        with pytest.raises(StorageError, match="strictly ascending"):
            parse(text, NAME)


@pytest.mark.parametrize("value", ["True", "False", "TRUE", "yes", "1", "0", "", " true", "true "])
def test_parse_refuses_a_malformed_consolidated_value(value):
    text = with_header(*MINIMAL[:3], f"consolidated: {value}")

    with pytest.raises(StorageError, match="field 'consolidated' must be true or false"):
        parse(text, NAME)


@pytest.mark.parametrize("value", ["manual", "Read", "ingestion ", "", "ingest"])
def test_parse_refuses_a_linked_by_value_that_is_not_allowed(value):
    text = with_header(*MINIMAL[:2], "previous: 3", f"linked_by: {value}", *MINIMAL[2:])

    with pytest.raises(StorageError, match="linked_by must be one of"):
        parse(text, NAME)


@pytest.mark.parametrize("field", ["previous", "collides_with"])
@pytest.mark.parametrize("value", ["0", "03", "-1", "x", "", "1.5"])
def test_parse_refuses_a_malformed_optional_number(field, value):
    if field == "previous":
        lines = [*MINIMAL[:2], f"previous: {value}", "linked_by: read", *MINIMAL[2:]]
    else:
        lines = [*MINIMAL[:2], f"collides_with: {value}", *MINIMAL[2:]]

    with pytest.raises(StorageError, match=f"field '{field}' must be a positive integer"):
        parse(with_header(*lines), NAME)


# ---------------------------------------------------------------- estrutura do arquivo


def test_parse_refuses_a_carriage_return_in_the_header():
    text = FULL_TEXT.replace("\n", "\r\n")

    with pytest.raises(StorageError, match="carriage return"):
        parse(text, NAME)


def test_parse_refuses_a_carriage_return_in_the_body_and_in_one_header_line():
    with pytest.raises(StorageError, match="carriage return"):
        parse(FULL_TEXT.replace("- she sold the flat", "- she sold\rthe flat"), NAME)
    with pytest.raises(StorageError, match="carriage return"):
        parse(FULL_TEXT.replace("id: 87\n", "id: 87\r\n"), NAME)


def test_parse_refuses_a_file_that_does_not_end_with_a_newline():
    with pytest.raises(StorageError, match="must end with a newline"):
        parse(FULL_TEXT.rstrip("\n"), NAME)


def test_parse_refuses_an_empty_file():
    with pytest.raises(StorageError, match="must end with a newline"):
        parse("", NAME)


def test_parse_refuses_a_closing_fence_without_the_final_newline():
    with pytest.raises(StorageError, match="must end with a newline"):
        parse("---\n" + "\n".join(MINIMAL) + "\n---", NAME)


def test_parse_accepts_a_file_with_an_empty_body():
    text = with_header(*MINIMAL, body="")

    assert parse(text, NAME)[1] == ""


@pytest.mark.parametrize(
    "text",
    ["\n", "id: 5\n", "--\nid: 5\n", "----\nid: 5\n", " ---\nid: 5\n", "\ufeff---\nid: 5\n"],
    ids=["newline", "no-fence", "short-fence", "long-fence", "indented-fence", "bom"],
)
def test_parse_refuses_a_file_that_does_not_start_with_the_fence(text):
    with pytest.raises(StorageError, match="first line must be '---'"):
        parse(text, NAME)


def test_parse_refuses_a_header_without_the_closing_fence():
    text = "---\n" + "".join(f"{line}\n" for line in MINIMAL)

    with pytest.raises(StorageError, match="closing '---' line is missing"):
        parse(text, NAME)


def test_parse_refuses_a_fence_with_trailing_space_as_closing():
    text = "---\n" + "".join(f"{line}\n" for line in MINIMAL) + "--- \n## Event 1\n"

    with pytest.raises(StorageError, match="is not a known field"):
        parse(text, NAME)


def test_parse_bytes_refuses_a_bom():
    data = b"\xef\xbb\xbf" + FULL_TEXT.encode("utf-8")

    with pytest.raises(StorageError, match="first line must be '---'"):
        parse_bytes(data, NAME)


def test_parse_bytes_refuses_bytes_that_are_not_utf8():
    data = FULL_TEXT.encode("utf-8").replace(b"Ana lives", b"Ana \xff\xfe lives")

    with pytest.raises(StorageError, match="not valid UTF-8"):
        parse_bytes(data, NAME)


def test_parse_bytes_refuses_utf16_text():
    with pytest.raises(StorageError, match="not valid UTF-8"):
        parse_bytes(FULL_TEXT.encode("utf-16"), NAME)


# ---------------------------------------------------------------- o corpo nao e interpretado


def test_parse_returns_the_body_exactly_as_written():
    body = "## Event 9\n- anything\n  goes here\n---\ntitle: not a field\n\n\n"

    assert parse(with_header(*MINIMAL, body=body), NAME)[1] == body


def test_parse_does_not_interpret_a_body_that_disagrees_with_the_events():
    head, body = parse(with_header(*MINIMAL, body="## Event 999\nrandom text\n"), NAME)

    assert head.events == (1,)
    assert body == "## Event 999\nrandom text\n"


def test_parse_splits_at_the_first_closing_fence_only():
    body = "---\nid: 99\n---\n"

    head, parsed_body = parse(with_header(*MINIMAL, body=body), NAME)

    assert head.id == 5
    assert parsed_body == body


# ---------------------------------------------------------------- erros


@pytest.mark.parametrize(
    "text",
    [
        "",
        FULL_TEXT.replace("\n", "\r\n"),
        FULL_TEXT.replace("id: 87", "id: x"),
        FULL_TEXT.replace("events: [31, 58]\n", ""),
        FULL_TEXT.replace("---\n## Event 31", "## Event 31"),
        FULL_TEXT.rstrip("\n"),
        FULL_TEXT.replace("previous: 42\n", ""),
        FULL_TEXT.replace("title: Ana lives in Santos.\n", "title: \n"),
    ],
)
def test_every_parse_error_carries_the_file_name(text):
    with pytest.raises(StorageError) as raised:
        parse(text, "Santos (87).md")

    assert str(raised.value).startswith("Santos (87).md: ")


def test_parse_bytes_errors_carry_the_file_name():
    with pytest.raises(StorageError) as raised:
        parse_bytes(b"\xff", "Santos (87).md")

    assert str(raised.value).startswith("Santos (87).md: ")


def test_parse_errors_do_not_repeat_the_content_of_the_file():
    text = with_header(
        "id: 5",
        f"title: {SENTINEL}\x01",
        "events: [1]",
        "consolidated: true",
        body=f"## Event 1\n- {SENTINEL}\n",
    )

    with pytest.raises(StorageError) as raised:
        parse(text, NAME)

    assert SENTINEL not in str(raised.value)

    text = with_header("id: 5", f"{SENTINEL}: 1", "events: [1]", "consolidated: true")
    with pytest.raises(StorageError) as raised:
        parse(text, NAME)

    assert SENTINEL not in str(raised.value)


def test_body_splits_an_excerpt_only_on_newline():
    body = render_body([Trigger(4, ("a\x0bb\u2028c\x85d\x1ce",))])

    assert body == "## Event 4\n- a\x0bb\u2028c\x85d\x1ce\n"


def test_body_keeps_the_trailing_newline_of_an_excerpt_as_an_empty_continuation_line():
    assert render_body([Trigger(4, ("text\n",))]) == "## Event 4\n- text\n  \n"
