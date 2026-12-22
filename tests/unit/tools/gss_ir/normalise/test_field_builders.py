"""Unit tests for scalar, UUID, UTF-8, and sub-byte field builders."""

from __future__ import annotations

import pytest

from tools.gss_ir.normalise.field_builders import _scalar, _subbyte_field, _utf8_field, _uuid_field
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.utf8 import parse_utf8_type
from tools.gss_ir.sources.gss import GssField
from tools.gss_ir.v1 import WireType


def _field(
    *,
    name: str = "Value",
    type_text: str = "uint16",
    size: str = "2",
    description: str = "",
) -> GssField:
    return GssField(field=name, type_text=type_text, size=size, description=description)


def test_scalar_preserves_explicit_transform_unit_and_sentinel() -> None:
    result = _scalar(
        _field(
            description="M = 2, d = -1, b = 0. Base Unit: org.bluetooth.unit.test. "
            'Allowed range is 0 to 10. A value of 0xFFFF represents "value is not known".'
        ),
        {"org.bluetooth.unit.test": 0x2700},
    )

    assert not isinstance(result, Unsupported)
    assert result.minimum == 0
    assert result.maximum == 50
    assert result.transform is not None
    assert result.unit is not None and result.unit.uuid == 0x2700
    assert result.sentinels[0].raw_value == 0xFFFF


def test_scalar_without_range_uses_closed_wire_domain() -> None:
    result = _scalar(_field(type_text="uint8", size="1"), {})

    assert not isinstance(result, Unsupported)
    assert (result.minimum, result.maximum) == (0, 255)


@pytest.mark.parametrize(
    ("raw", "rule"),
    [
        (_field(name="()", type_text="uint8", size="1"), "field_name"),
        (_field(type_text="unknown", size="1"), "wire_type"),
        (_field(size="3"), "fixed_size"),
        (_field(description="M = 0, d = 0, b = 0"), "transform"),
        (_field(description="Base Unit: org.bluetooth.unit.missing."), "unit"),
        (_field(description='A value of 1 represents "unrecognised meaning".'), "sentinel"),
        (_field(description="0x01 is prohibited"), "prohibited"),
    ],
)
def test_scalar_reports_the_first_invalid_phrase(raw: GssField, rule: str) -> None:
    result = _scalar(raw, {})

    assert isinstance(result, Unsupported)
    assert result.rule == rule


def test_uuid_and_utf8_fields_are_tail_values() -> None:
    uuid = _uuid_field(_field(type_text="gatt_uuid", size="2 or 16"))
    utf8_type = parse_utf8_type(r"utf8s\{8\}")
    assert utf8_type is not None
    utf8 = _utf8_field(_field(type_text=r"utf8s\{8\}", size="8"), utf8_type, {})

    assert not isinstance(uuid, Unsupported)
    assert uuid.wire_type is WireType.GATT_UUID
    assert not isinstance(utf8, Unsupported)
    assert utf8.wire_type is WireType.UTF8
    assert utf8.utf8_capacity == 8


@pytest.mark.parametrize("description", ["M = 1, d = 0, b = 0", "Base Unit: org.bluetooth.unit.missing."])
def test_utf8_rejects_scalar_semantics(description: str) -> None:
    utf8_type = parse_utf8_type("utf8s")
    assert utf8_type is not None
    result = _utf8_field(_field(type_text="utf8s", size="variable", description=description), utf8_type, {})

    assert isinstance(result, Unsupported)
    assert result.rule == ("unit" if "Base Unit" in description else "utf8")


def test_subbyte_defaults_plain_and_reserved_domains() -> None:
    plain = _subbyte_field(_field(type_text="uint3", size="3"), WireType.UINT3, {})
    reserved = _subbyte_field(
        _field(
            type_text="uint3",
            size="3",
            description="Reserved for Future Use (RFU). Shall be set to 0.",
        ),
        WireType.UINT3,
        {},
    )

    assert not isinstance(plain, Unsupported)
    assert (plain.minimum, plain.maximum) == (0, 7)
    assert plain.rfu is False
    assert not isinstance(reserved, Unsupported)
    assert (reserved.minimum, reserved.maximum) == (0, 0)
    assert reserved.rfu is True
