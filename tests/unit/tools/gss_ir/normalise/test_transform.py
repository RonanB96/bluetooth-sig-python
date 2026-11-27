"""Unit tests for the matching normaliser module."""

from __future__ import annotations

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.transform import parse_transform


def test_transform_parses_sig_punctuation() -> None:
    plain = parse_transform("Represented values: M = 1, d = -2, b = 0")
    conjunction = parse_transform("M = 1, d = 3, and b = 0")
    spaced = parse_transform("M = 1, d = - 7, b = 0")

    assert plain is not None and not isinstance(plain, Unsupported)
    assert plain.coefficient == 1
    assert plain.decimal_exponent == -2
    assert plain.binary_exponent == 0
    assert conjunction is not None and not isinstance(conjunction, Unsupported)
    assert conjunction.decimal_exponent == 3
    assert spaced is not None and not isinstance(spaced, Unsupported)
    assert spaced.decimal_exponent == -7


def test_absent_transform_uses_identity() -> None:
    assert parse_transform("Base Unit: org.bluetooth.unit.percentage.") is None


def test_transform_rejects_a_partial_sentence() -> None:
    result = parse_transform("M = 1, d = -2")

    assert isinstance(result, Unsupported)
    assert result.rule == "transform"


def test_zero_coefficient_is_a_parsed_transform() -> None:
    parsed = parse_transform("M = 0, d = 0, b = 0")

    assert parsed is not None and not isinstance(parsed, Unsupported)
    assert parsed.coefficient == 0
