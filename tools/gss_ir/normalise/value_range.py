"""Displayed range endpoints converted to raw integers."""

from __future__ import annotations

import re
from fractions import Fraction

from .result import Unsupported

_RULE = "range"
# A name gloss may follow either endpoint: "1 (January) to 12 (December)".
# A gloss that itself contains "to" is a displayed restatement of a raw step count,
# as in "0 to 253 (0s to 31.625s)", and is not part of the endpoint.
# Hex comes first so "0xFFFFFFFF" is not read as decimal 0.
_NAME_GLOSS = r"(?:\s*\((?![^)]*\bto\b)[^)]*\))?"
_NUMBER = r"(?:0x[0-9A-Fa-f]+|[-+]?\d+(?:\.\d+)?)"
_ENDPOINT = rf"{_NUMBER}{_NAME_GLOSS}"
_RANGE = re.compile(
    rf"(?:Allowed\s+range\s+is|Range)\s*:?\s*(?:from\s+)?"
    rf"(?P<lo>{_ENDPOINT})\s+to\s+"
    rf"(?P<hi>{_ENDPOINT})",
    re.IGNORECASE,
)
_RAW_STEP_GLOSS = re.compile(r"\s*\([^)]*\bto\b", re.IGNORECASE)
_MINIMUM = re.compile(rf"(?m)^\s*Minimum(?:\s+value)?\s*:\s*(?P<value>{_NUMBER})")
_MAXIMUM = re.compile(rf"(?m)^\s*Maximum(?:\s+value)?\s*:\s*(?P<value>{_NUMBER})")


def round_ties_away_from_zero(value: Fraction) -> int:
    """Round an exact rational to an integer, with ties away from zero.

    Args:
        value: Exact quotient.

    Returns:
        The rounded integer.
    """
    if value.denominator == 1:
        return int(value.numerator)
    negative = value < 0
    absolute = -value if negative else value
    quotient, remainder = divmod(absolute.numerator, absolute.denominator)
    if remainder * 2 >= absolute.denominator:
        quotient += 1
    if negative:
        return -quotient
    return quotient


def _endpoint_number(token: str) -> str:
    number, _separator, _gloss = token.partition("(")
    return number.strip()


def displayed_to_raw(token: str, coefficient: int, decimal_exponent: int, binary_exponent: int) -> int:
    """Convert one displayed endpoint to a raw integer.

    Args:
        token: Decimal text, without a trailing sentence mark.
        coefficient: Transform ``M``. Zero is rejected by the caller.
        decimal_exponent: Transform ``d``.
        binary_exponent: Transform ``b``.

    Returns:
        Raw integer, rounded with ties away from zero.
    """
    stripped = token.strip()
    endpoint = Fraction(int(stripped, 16)) if stripped[:2].lower() == "0x" else Fraction(stripped)
    scale = Fraction(coefficient) * (Fraction(10) ** decimal_exponent) * (Fraction(2) ** binary_exponent)
    return round_ties_away_from_zero(endpoint / scale)


def parse_range(
    description: str,
    *,
    coefficient: int,
    decimal_exponent: int,
    binary_exponent: int,
) -> tuple[int, int] | Unsupported:
    """Parse displayed endpoints and store them as raw integers.

    Args:
        description: Raw field description.
        coefficient: Transform ``M``.
        decimal_exponent: Transform ``d``.
        binary_exponent: Transform ``b``.

    Returns:
        Raw minimum and maximum, or an unsupported result when no range is parsed.
    """
    if coefficient == 0:
        return Unsupported(rule="transform", detail="coefficient must not be zero")
    match = _RANGE.search(description)
    if match is not None and _RAW_STEP_GLOSS.match(description[match.end() :]):
        match = None
    if match is not None:
        low = _endpoint_number(match.group("lo"))
        high = _endpoint_number(match.group("hi"))
    else:
        minimum = _MINIMUM.search(description)
        maximum = _MAXIMUM.search(description)
        if minimum is None or maximum is None:
            return Unsupported(rule=_RULE, detail="range is absent")
        low = minimum.group("value")
        high = maximum.group("value")
    return (
        displayed_to_raw(low, coefficient, decimal_exponent, binary_exponent),
        displayed_to_raw(high, coefficient, decimal_exponent, binary_exponent),
    )
