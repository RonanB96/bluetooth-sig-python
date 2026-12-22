"""Unit tests for the matching normaliser module."""

from __future__ import annotations

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.value_range import displayed_to_raw, parse_range


def test_range_sentences_convert_with_integer_arithmetic() -> None:
    temperature = parse_range(
        "Allowed range is: -273.15 to 327.67.",
        coefficient=1,
        decimal_exponent=-2,
        binary_exponent=0,
    )
    battery = parse_range(
        "Allowed range is 0 to 100.",
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=0,
    )
    labelled = parse_range(
        "Range: 1 to 2",
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=0,
    )
    lines = parse_range(
        "Minimum: 0\nMaximum: 65534",
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=0,
    )

    month = parse_range(
        "Valid range 1 (January) to 12 (December).",
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=0,
    )
    zone = parse_range(
        "Valid range from -48 to +56.",
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=0,
    )
    esl_time = parse_range(
        "Allowed range is 0 to 0xFFFFFFFF.",
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=0,
    )
    object_id = parse_range(
        "Allowed range is: 0x000000000100 to 0xFFFFFFFFFFFF.",
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=0,
    )

    assert temperature == (-27315, 32767)
    assert battery == (0, 100)
    assert labelled == (1, 2)
    assert lines == (0, 65534)
    assert month == (1, 12)
    assert zone == (-48, 56)
    assert esl_time == (0, 0xFFFFFFFF)
    assert object_id == (0x100, 0xFFFFFFFFFFFF)


def test_hexadecimal_range_endpoints_are_not_read_as_decimal() -> None:
    kwargs = {"coefficient": 1, "decimal_exponent": 0, "binary_exponent": 0}

    assert parse_range("Allowed range is 0x00 to 0xFF.", **kwargs) == (0x00, 0xFF)
    assert parse_range("Allowed range is 0x01F3 to 0xFFFE.", **kwargs) == (0x01F3, 0xFFFE)
    assert parse_range("Allowed range is 0 to 0xFFFFFFFF.", **kwargs) == (0, 0xFFFFFFFF)
    assert parse_range("Minimum: 0x00\nMaximum: 0xFF", **kwargs) == (0x00, 0xFF)
    assert parse_range(
        "Allowed range is: 0x000000000100 to 0xFFFFFFFFFFFF.",
        **kwargs,
    ) == (0x100, 0xFFFFFFFFFFFF)


def test_raw_step_count_with_a_displayed_gloss_is_not_scaled() -> None:
    result = parse_range(
        "Valid range from 0 to 253 (0s to 31.625s).",
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=-3,
    )

    assert isinstance(result, Unsupported)
    assert result.detail == "range is absent"


def test_range_rounds_ties_away_from_zero() -> None:
    assert displayed_to_raw("1.5", 1, 0, 0) == 2
    assert displayed_to_raw("-1.5", 1, 0, 0) == -2


def test_range_rejects_missing_text() -> None:
    result = parse_range("No range is declared.", coefficient=1, decimal_exponent=0, binary_exponent=0)

    assert isinstance(result, Unsupported)
    assert result.rule == "range"
