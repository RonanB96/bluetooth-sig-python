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

    assert temperature == (-27315, 32767)
    assert battery == (0, 100)
    assert labelled == (1, 2)
    assert lines == (0, 65534)


def test_range_rounds_ties_away_from_zero() -> None:
    assert displayed_to_raw("1.5", 1, 0, 0) == 2
    assert displayed_to_raw("-1.5", 1, 0, 0) == -2


def test_range_rejects_missing_text() -> None:
    result = parse_range("No range is declared.", coefficient=1, decimal_exponent=0, binary_exponent=0)

    assert isinstance(result, Unsupported)
    assert result.rule == "range"
