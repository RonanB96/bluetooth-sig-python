"""Unit tests for the matching normaliser module."""

from __future__ import annotations

import pytest

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.wire_type import integer_domain, parse_wire_type
from tools.gss_ir.v1 import WireType


@pytest.mark.parametrize("type_text", ["uint8", "sint16", "uint24", "sint32", "medfloat16", "float32"])
def test_wire_type_accepts_fixed_width_types(type_text: str) -> None:
    assert parse_wire_type(type_text) == WireType(type_text)


@pytest.mark.parametrize(
    ("type_text", "expected"),
    [
        ("boolean", WireType.BOOLEAN8),
        ("boolean[8]", WireType.BOOLEAN8),
        ("boolean[16]", WireType.BOOLEAN16),
        ("boolean[24]", WireType.BOOLEAN24),
        ("boolean[32]", WireType.BOOLEAN32),
        ("int16", WireType.SINT16),
    ],
)
def test_wire_type_stores_gss_names_as_enumerators(type_text: str, expected: WireType) -> None:
    assert parse_wire_type(type_text) == expected


def test_wire_type_accepts_uint128() -> None:
    assert parse_wire_type("uint128") == WireType.UINT128


def test_wire_type_accepts_signed_magnitude32() -> None:
    assert parse_wire_type("signed_magnitude32") == WireType.SIGNED_MAGNITUDE32
    assert integer_domain(WireType.SIGNED_MAGNITUDE32) == (-(2**31 - 1), 2**31 - 1)


@pytest.mark.parametrize(
    "type_text",
    ["gatt_uuid", "uint16[n]"],
)
def test_wire_type_rejects_other_types(type_text: str) -> None:
    result = parse_wire_type(type_text)

    assert isinstance(result, Unsupported)
    assert result.rule == "wire_type"
