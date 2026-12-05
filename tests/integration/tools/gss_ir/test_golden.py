"""Resolved IR fields of the pilot characteristics."""

from __future__ import annotations

import msgspec

from tools.gss_ir.normalise import Unsupported, normalise_identifier
from tools.gss_ir.v1 import (
    ScalarField,
    Sentinel,
    SentinelMeaning,
    Transform,
    UnitRef,
    WireType,
)

_CELSIUS = UnitRef(identifier="org.bluetooth.unit.thermodynamic_temperature.degree_celsius", uuid=0x272F)


def _temperature_field(name: str) -> ScalarField:
    return ScalarField(
        name=name,
        wire_type=WireType.SINT16,
        minimum=-27315,
        maximum=32767,
        transform=Transform(decimal_exponent=-2),
        unit=_CELSIUS,
        sentinels=(Sentinel(raw_value=-32768, meaning=SentinelMeaning.NOT_KNOWN),),
    )


def _resolved_fields(identifier: str, uuid: int) -> tuple[ScalarField, ...]:
    """Normalise one characteristic and return its fields without the source prose."""
    result = normalise_identifier(identifier)

    assert not isinstance(result, Unsupported)
    assert result.identifier == identifier
    assert result.uuid == uuid
    return tuple(msgspec.structs.replace(field, description="") for field in result.fields)


def test_battery_level_fields() -> None:
    fields = _resolved_fields("org.bluetooth.characteristic.battery_level", 0x2A19)

    assert fields == (
        ScalarField(
            name="battery_level",
            wire_type=WireType.UINT8,
            minimum=0,
            maximum=100,
            unit=UnitRef(identifier="org.bluetooth.unit.percentage", uuid=0x27AD),
        ),
    )


def test_temperature_fields() -> None:
    fields = _resolved_fields("org.bluetooth.characteristic.temperature", 0x2A6E)

    assert fields == (_temperature_field("temperature"),)


def test_temperature_range_copies_two_scalars() -> None:
    fields = _resolved_fields("org.bluetooth.characteristic.temperature_range", 0x2B10)

    assert fields == (_temperature_field("minimum"), _temperature_field("maximum"))
