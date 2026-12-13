"""Entrada do `event` (PRD E2, §5.3, M2.2.1): normalização e recusas, antes de qualquer chamada."""

import unicodedata
from datetime import UTC, datetime

import pytest

from llm_memory.ingestion.errors import IngestionError
from llm_memory.ingestion.text import (
    MAX_EVENT_CHARS,
    MAX_SOURCE_CHARS,
    decode_event_bytes,
    normalize_event_text,
    received_at_now,
    validate_occurred_at,
    validate_received_at,
    validate_source,
)

SENTINEL = "sentinel-text-must-not-appear-in-errors"


def test_ingestion_error_is_a_value_error():
    assert issubclass(IngestionError, ValueError)


# ------------------------------------------------------------------ normalização (D-E2-2)


def test_crlf_and_cr_become_lf():
    assert normalize_event_text("a\r\nb\rc\nd\r\n\r\ne") == "a\nb\nc\nd\n\ne"


def test_a_lone_lf_and_other_text_are_kept():
    assert normalize_event_text("linha 1\nlinha 2\t fim  ") == "linha 1\nlinha 2\t fim  "


def test_nfd_becomes_nfc():
    nfd = unicodedata.normalize("NFD", "Café não é ação")
    assert nfd != "Café não é ação"

    assert normalize_event_text(nfd) == "Café não é ação"


def test_the_normalization_is_idempotent():
    once = normalize_event_text("Ana\r\nmoveu-se para Cafe\u0301.")

    assert normalize_event_text(once) == once


def test_bom_is_removed_from_bytes():
    assert normalize_event_text("\ufeffAna mora em Santos.".encode()) == "Ana mora em Santos."


def test_bom_is_removed_from_a_string():
    assert normalize_event_text("\ufeffAna") == "Ana"


def test_only_the_initial_bom_is_removed():
    assert normalize_event_text("\ufeffa\ufeffb") == "a\ufeffb"


def test_bytes_are_decoded_as_utf8_and_normalized():
    raw = "Ação\r\nnão".encode()

    assert normalize_event_text(raw) == "Ação\nnão"


def test_invalid_utf8_is_refused_without_the_text():
    raw = SENTINEL.encode() + b"\xff\xfe"

    with pytest.raises(IngestionError, match="not valid UTF-8") as error:
        normalize_event_text(raw)

    assert SENTINEL not in str(error.value)
    assert f"offset {len(SENTINEL)}" in str(error.value)


def test_decode_event_bytes_is_strict():
    with pytest.raises(IngestionError, match="not valid UTF-8"):
        decode_event_bytes(b"\xc3\x28")


def test_an_encoded_surrogate_in_bytes_is_invalid_utf8():
    with pytest.raises(IngestionError, match="not valid UTF-8"):
        normalize_event_text(b"\xed\xa0\x80")


@pytest.mark.parametrize(
    "raw", ["", "   ", "\n\t \r\n", "\ufeff", b"", b"\xef\xbb\xbf  \n", "\u00a0"]
)
def test_empty_or_whitespace_only_text_is_refused(raw):
    with pytest.raises(IngestionError, match="empty or has only whitespace"):
        normalize_event_text(raw)


def test_text_at_the_limit_is_accepted():
    text = "a" * MAX_EVENT_CHARS

    assert normalize_event_text(text) == text


def test_text_above_the_limit_is_refused_with_counts_and_no_text():
    with pytest.raises(IngestionError, match="limit is 200000") as error:
        normalize_event_text(SENTINEL[0] * (MAX_EVENT_CHARS + 1))

    assert "200001 characters" in str(error.value)


def test_the_limit_counts_characters_after_the_normalization():
    # 70.000 `a\r\n` são 210.000 caracteres, mas 140.000 depois da normalização
    assert len(normalize_event_text("a\r\n" * 70_000)) == 140_000
    # NFD "é" (2 caracteres) vira 1: 150.000 deles passam do limite antes, não depois
    assert len(normalize_event_text(unicodedata.normalize("NFD", "é") * 150_000)) == 150_000
    # e o limite vale para os caracteres depois de normalizados
    with pytest.raises(IngestionError, match="limit is 200000"):
        normalize_event_text("a" * MAX_EVENT_CHARS + "\r\n")


def test_a_lone_surrogate_is_refused_without_the_text():
    with pytest.raises(IngestionError, match="lone surrogate") as error:
        normalize_event_text(SENTINEL + "\ud800")

    assert SENTINEL not in str(error.value)


def test_a_valid_pair_of_astral_characters_is_not_a_lone_surrogate():
    assert normalize_event_text("ok \U0001f600") == "ok \U0001f600"


# ------------------------------------------------------------------ occurred_at


@pytest.mark.parametrize(
    "value",
    ["2026-12-13", "2026-12-13T10:20:30", "2026-12-13T10:20:30Z", "2026-12-13T10:20:30-03:00"],
)
def test_occurred_at_is_kept_as_it_came(value):
    assert validate_occurred_at(value) == value


@pytest.mark.parametrize("value", ["", "ontem", "13/12/2026", "2026-13-40", SENTINEL])
def test_an_invalid_occurred_at_is_refused_without_the_value(value):
    with pytest.raises(IngestionError, match="occurred_at is not an ISO 8601") as error:
        validate_occurred_at(value)

    assert SENTINEL not in str(error.value)


# ------------------------------------------------------------------ source


def test_a_source_of_one_line_up_to_the_limit_is_kept():
    assert validate_source("chat com a Ana") == "chat com a Ana"
    assert validate_source("é" * MAX_SOURCE_CHARS) == "é" * MAX_SOURCE_CHARS


@pytest.mark.parametrize("value", ["a\nb", "a\rb", "a\r\nb", "a\u2028b", "a\x0bb"])
def test_a_source_with_a_line_break_is_refused(value):
    with pytest.raises(IngestionError, match="source contains a line break"):
        validate_source(value)


def test_a_source_above_the_limit_is_refused_without_the_text():
    with pytest.raises(IngestionError, match="limit is 200") as error:
        validate_source(SENTINEL[0] * (MAX_SOURCE_CHARS + 1))

    assert "201 characters" in str(error.value)


def test_a_source_with_a_lone_surrogate_is_refused():
    with pytest.raises(IngestionError, match="source contains a lone surrogate"):
        validate_source("a\udc00")


# ------------------------------------------------------------------ received_at


def test_received_at_in_utc_is_accepted():
    assert validate_received_at("2026-12-13T09:08:07Z") == "2026-12-13T09:08:07Z"


@pytest.mark.parametrize(
    "value",
    [
        "",
        "2026-12-13T09:08:07",
        "2026-12-13T09:08:07+00:00",
        "2026-12-13 09:08:07Z",
        "2026-12-13T09:08:07.123Z",
        "2026-12-13T09:08:07z",
        "2026-12-13T9:08:07Z",
        "2026-1-3T09:08:07Z",
        "2026-02-30T09:08:07Z",
        "2026-12-13T24:00:00Z",
    ],
)
def test_received_at_in_another_format_is_refused(value):
    with pytest.raises(IngestionError, match="received_at is not UTC"):
        validate_received_at(value)


def test_received_at_now_is_valid_and_close_to_the_clock():
    before = datetime.now(UTC).replace(microsecond=0)

    value = received_at_now()

    assert validate_received_at(value) == value
    moment = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    assert 0 <= (moment - before).total_seconds() < 5
