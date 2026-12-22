"""Construct resolved scalar fields from independent phrase-rule results."""

from __future__ import annotations

from dataclasses import replace

from tools.gss_ir.sources import GssField
from tools.gss_ir.v1 import ScalarField, Transform, WireType, with_uuid_kind

from .field_name import parse_field_name
from .fixed_size import parse_fixed_size
from .fixed_uuid import fixed_uuid
from .gatt_uuid import parse_gatt_uuid_size
from .prohibited import parse_prohibited
from .result import Unsupported
from .sentinel import parse_sentinels
from .subbyte import parse_subbyte_size, subbyte_domain
from .transform import parse_transform
from .unit import parse_unit
from .utf8 import Utf8Type, parse_utf8_size
from .value_names import _reserved
from .value_range import parse_range
from .wire_type import implicit_raw_domain, integer_domain, parse_wire_type


def _field_rfu(description: str) -> bool:
    return bool(description.strip()) and _reserved(description)


def _factors(transform: Transform | None) -> tuple[int, int, int]:
    if transform is None:
        return (1, 0, 0)
    return (transform.coefficient, transform.decimal_exponent, transform.binary_exponent)


_ATTACHED_SIZES = frozenset(
    {
        "n",
        "0 to n",
        "same as characteristic it is attached to",
    }
)


def _attached_field(raw: GssField) -> ScalarField | Unsupported | None:
    """Build a field whose format is the attached characteristic's single scalar."""
    wire = parse_wire_type(raw.type_text)
    if isinstance(wire, Unsupported) or wire is not WireType.ATTACHED_CHARACTERISTIC:
        return None
    name = parse_field_name(raw.field)
    if isinstance(name, Unsupported):
        return name
    if raw.size.strip().casefold() not in _ATTACHED_SIZES:
        return Unsupported(rule="fixed_size", detail=f"size {raw.size!r} is not an attached-characteristic size")
    return ScalarField(
        name=name,
        wire_type=WireType.ATTACHED_CHARACTERISTIC,
        minimum=0,
        maximum=0,
        description=raw.description,
    )


def _uuid_field(raw: GssField) -> ScalarField | Unsupported:
    name = parse_field_name(raw.field)
    if isinstance(name, Unsupported):
        return name
    unsupported = parse_gatt_uuid_size(raw.size)
    if unsupported is not None:
        return unsupported
    return ScalarField(
        name=name,
        wire_type=WireType.GATT_UUID,
        minimum=0,
        maximum=0,
        description=raw.description,
    )


def _fixed_uuid_field(raw: GssField, units: dict[str, int]) -> ScalarField | Unsupported | None:
    fixed = fixed_uuid(raw.type_text)
    if fixed is None:
        return None
    wire, kind = fixed
    field = _scalar(replace(raw, type_text=wire.value), units)
    if isinstance(field, Unsupported):
        return field
    return with_uuid_kind(field, kind)


def _utf8_field(raw: GssField, utf8: Utf8Type, units: dict[str, int]) -> ScalarField | Unsupported:
    name = parse_field_name(raw.field)
    if isinstance(name, Unsupported):
        return name
    sized = parse_utf8_size(raw.size, utf8.capacity)
    if isinstance(sized, Unsupported):
        return sized
    transform = parse_transform(raw.description)
    if isinstance(transform, Unsupported):
        return transform
    if transform is not None:
        return Unsupported(rule="utf8", detail="utf8 field has a transform")
    unit = parse_unit(raw.description, units)
    if isinstance(unit, Unsupported):
        return unit
    sentinels = parse_sentinels(raw.description, WireType.UTF8)
    if isinstance(sentinels, Unsupported):
        return sentinels
    prohibited = parse_prohibited(raw.description)
    if isinstance(prohibited, Unsupported):
        return prohibited
    return ScalarField(
        name=name,
        wire_type=WireType.UTF8,
        minimum=0,
        maximum=0,
        description=raw.description,
        unit=unit,
        sentinels=sentinels,
        utf8_capacity=sized,
    )


def _subbyte_field(raw: GssField, wire: WireType, units: dict[str, int]) -> ScalarField | Unsupported:
    name = parse_field_name(raw.field)
    if isinstance(name, Unsupported):
        return name
    sized = parse_subbyte_size(raw.size, wire)
    if isinstance(sized, Unsupported):
        return sized
    transform = parse_transform(raw.description)
    if isinstance(transform, Unsupported):
        return transform
    coefficient, decimal_exponent, binary_exponent = _factors(transform)
    if coefficient == 0:
        return Unsupported(rule="transform", detail="coefficient must not be zero")
    unit = parse_unit(raw.description, units)
    if isinstance(unit, Unsupported):
        return unit
    endpoints = parse_range(
        raw.description,
        coefficient=coefficient,
        decimal_exponent=decimal_exponent,
        binary_exponent=binary_exponent,
    )
    rfu = _field_rfu(raw.description)
    if isinstance(endpoints, Unsupported) and endpoints.detail == "range is absent":
        endpoints = (
            (0, 0)
            if raw.description.casefold().strip() == "reserved for future use (rfu). shall be set to 0."
            else subbyte_domain(wire)
        )
    if isinstance(endpoints, Unsupported):
        return endpoints
    sentinels = parse_sentinels(raw.description, wire)
    if isinstance(sentinels, Unsupported):
        return sentinels
    prohibited = parse_prohibited(raw.description)
    if isinstance(prohibited, Unsupported):
        return prohibited
    minimum, maximum = endpoints
    return ScalarField(
        name=name,
        wire_type=wire,
        minimum=minimum,
        maximum=maximum,
        description=raw.description,
        transform=transform,
        unit=unit,
        sentinels=sentinels,
        rfu=rfu,
    )


def _scalar(
    raw: GssField,
    units: dict[str, int],
    *,
    absent_domain: tuple[int, int] | None = None,
) -> ScalarField | Unsupported:
    name = parse_field_name(raw.field)
    if isinstance(name, Unsupported):
        return name
    wire = parse_wire_type(raw.type_text)
    if isinstance(wire, Unsupported):
        return wire
    sized = parse_fixed_size(raw.size, wire, size_in_bits=raw.size_in_bits)
    if isinstance(sized, Unsupported):
        return sized
    transform = parse_transform(raw.description)
    if isinstance(transform, Unsupported):
        return transform
    coefficient, decimal_exponent, binary_exponent = _factors(transform)
    if coefficient == 0:
        return Unsupported(rule="transform", detail="coefficient must not be zero")
    unit = parse_unit(raw.description, units)
    if isinstance(unit, Unsupported):
        return unit
    endpoints = parse_range(
        raw.description,
        coefficient=coefficient,
        decimal_exponent=decimal_exponent,
        binary_exponent=binary_exponent,
    )
    if isinstance(endpoints, Unsupported) and endpoints.detail == "range is absent":
        domain = implicit_raw_domain(wire)
        if domain is None:
            domain = absent_domain
        if domain is None:
            # No stated range means no check beyond what the wire type can hold.
            domain = integer_domain(wire)
        if domain is not None:
            endpoints = domain
    if isinstance(endpoints, Unsupported):
        return endpoints
    sentinels = parse_sentinels(raw.description, wire)
    if isinstance(sentinels, Unsupported):
        return sentinels
    prohibited = parse_prohibited(raw.description)
    if isinstance(prohibited, Unsupported):
        return prohibited
    minimum, maximum = endpoints
    return ScalarField(
        name=name,
        wire_type=wire,
        minimum=minimum,
        maximum=maximum,
        description=raw.description,
        transform=transform,
        unit=unit,
        sentinels=sentinels,
        rfu=_field_rfu(raw.description),
    )
