"""Unit tests for the matching normaliser module."""

from __future__ import annotations

import pytest

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.sentinel import parse_sentinels
from tools.gss_ir.v1 import SentinelMeaning, WireType


def test_temperature_sentinel_is_signed_not_known() -> None:
    parsed = parse_sentinels('A value of 0x8000 represents "value is not known".', WireType.SINT16)

    assert not isinstance(parsed, Unsupported)
    assert parsed[0].raw_value == -32768
    assert parsed[0].meaning is SentinelMeaning.NOT_KNOWN


def test_sentinel_punctuation_variants() -> None:
    curly_single = parse_sentinels(
        "A value of 0xFFFF represents \u2018value is not known\u2019.",
        WireType.UINT16,
    )
    curly_double = parse_sentinels(
        "A value of 127 represents \u201dvalue is not known\u201d.",
        WireType.SINT8,
    )
    ascii_single = parse_sentinels("A value of 0xFF represents 'value is not known'.", WireType.UINT8)
    colon = parse_sentinels("A value of 0xFFFFFF represents: Unknown", WireType.UINT32)
    year = parse_sentinels(
        "In addition to the above range, a special value is defined: 0 = Year is not known",
        WireType.UINT16,
    )

    assert not isinstance(curly_single, Unsupported)
    assert curly_single[0].meaning is SentinelMeaning.NOT_KNOWN
    assert not isinstance(curly_double, Unsupported)
    assert curly_double[0].raw_value == 127
    assert not isinstance(ascii_single, Unsupported)
    assert ascii_single[0].raw_value == 0xFF
    assert not isinstance(colon, Unsupported)
    assert colon[0].raw_value == 0xFFFFFF
    assert colon[0].meaning is SentinelMeaning.NOT_KNOWN
    assert not isinstance(year, Unsupported)
    assert year[0].raw_value == 0
    assert year[0].meaning is SentinelMeaning.NOT_KNOWN


def test_value_of_means_not_known() -> None:
    year = parse_sentinels("A value of 0 means that the year is not known.", WireType.UINT16)
    zone = parse_sentinels("A value of -128 means that the time zone offset is not known.", WireType.SINT8)

    assert not isinstance(year, Unsupported)
    assert year[0].raw_value == 0
    assert year[0].meaning is SentinelMeaning.NOT_KNOWN
    assert not isinstance(zone, Unsupported)
    assert zone[0].raw_value == -128
    assert zone[0].meaning is SentinelMeaning.NOT_KNOWN


def test_or_greater_sentinel_keeps_the_declared_raw_value() -> None:
    co2 = parse_sentinels(
        "Allowed range is: 0 to 65533.\n"
        'A value of 0xFFFE represents "value is 65534 or greater".\n'
        'A value of 0xFFFF represents "value is not known".',
        WireType.UINT16,
    )
    noise = parse_sentinels(
        "A value of 0xFE represents \u2018value is 254 or greater\u2019.",
        WireType.UINT8,
    )

    assert not isinstance(co2, Unsupported)
    assert [(item.raw_value, item.meaning) for item in co2] == [
        (0xFFFE, SentinelMeaning.OR_GREATER),
        (0xFFFF, SentinelMeaning.NOT_KNOWN),
    ]
    assert not isinstance(noise, Unsupported)
    assert noise[0].raw_value == 0xFE
    assert noise[0].meaning is SentinelMeaning.OR_GREATER


def test_or_greater_rejects_a_looser_phrase() -> None:
    result = parse_sentinels('A value of 0xFFFE represents "65534 or greater".', WireType.UINT16)

    assert isinstance(result, Unsupported)
    assert result.rule == "sentinel"


def test_unavailable_and_unset_sentinels_use_library_statuses() -> None:
    unavailable = parse_sentinels('A value of 0xFFFFFFFF represents "UNAVAILABLE".', WireType.SINT32)
    unset = parse_sentinels('A value of 0x0000 represents "value is not yet set".', WireType.UINT16)
    requested = parse_sentinels(
        'A value of 0xFFFF represents "no specific value is requested".',
        WireType.UINT16,
    )

    assert not isinstance(unavailable, Unsupported)
    assert unavailable[0].raw_value == -1
    assert unavailable[0].meaning is SentinelMeaning.NOT_AVAILABLE
    assert not isinstance(unset, Unsupported)
    assert unset[0].meaning is SentinelMeaning.NOT_CONFIGURED
    assert not isinstance(requested, Unsupported)
    assert requested[0].raw_value == 0xFFFF
    assert requested[0].meaning is SentinelMeaning.NOT_CONFIGURED


def test_not_configured_keeps_the_wire_pattern() -> None:
    latitude = parse_sentinels(
        'A value of 0x80000000 represents "Latitude characteristic is not configured".',
        WireType.SIGNED_MAGNITUDE32,
    )
    east = parse_sentinels(
        'A value of 0x8000 represents "Local East Coordinate information is not configured".',
        WireType.SINT16,
    )

    assert not isinstance(latitude, Unsupported)
    assert latitude[0].raw_value == 0x80000000
    assert latitude[0].meaning is SentinelMeaning.NOT_CONFIGURED
    assert not isinstance(east, Unsupported)
    assert east[0].raw_value == -32768
    assert east[0].meaning is SentinelMeaning.NOT_CONFIGURED


@pytest.mark.parametrize(
    "sentence",
    [
        'The special value of 0xFF for User ID represents "unknown user".',
        "A value of 0xFFFFFE represents: Greater than 0xFFFFFD",
        'A value of 0x007FFFFE represents "NaN".',
    ],
)
def test_sentinel_rejects_meanings_without_a_status(sentence: str) -> None:
    result = parse_sentinels(sentence, WireType.UINT32)

    assert isinstance(result, Unsupported)
    assert result.rule == "sentinel"
