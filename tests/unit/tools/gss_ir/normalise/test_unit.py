"""Unit tests for the matching normaliser module."""

from __future__ import annotations

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.unit import parse_unit
from tools.gss_ir.v1 import UnitRef

CELSIUS = "org.bluetooth.unit.thermodynamic_temperature.degree_celsius"


def test_unit_joins_assigned_numbers() -> None:
    units = {
        CELSIUS: 0x272F,
        "org.bluetooth.unit.percentage": 0x27AD,
    }
    celsius = parse_unit(
        "Base Unit: org.bluetooth.unit.thermodynamic_temperature.degree_celsius",
        units,
    )
    percentage = parse_unit("Base Unit: org.bluetooth.unit.percentage.", units)

    assert celsius is not None and not isinstance(celsius, Unsupported)
    assert celsius.uuid == 0x272F
    assert percentage is not None and not isinstance(percentage, Unsupported)
    assert percentage.identifier == "org.bluetooth.unit.percentage"
    assert percentage.uuid == 0x27AD


def test_unknown_unit_is_unsupported() -> None:
    result = parse_unit("Base Unit: org.bluetooth.unit.not_assigned.", {})

    assert isinstance(result, Unsupported)
    assert result.rule == "unit"


def test_whole_token_spelling_uses_the_assigned_identifier() -> None:
    metre = "org.bluetooth.unit.length.metre"
    density = "org.bluetooth.unit.density.kilogram_per_cubic_metre"
    acceleration = "org.bluetooth.unit.acceleration.metres_per_second_squared"
    units = {metre: 0x2701, density: 0x2715, acceleration: 0x2713}

    length = parse_unit("Unit: org.bluetooth.unit.length.meter", units)
    cubic = parse_unit("Unit: org.bluetooth.unit.density.kilogram_per_cubic_meter", units)
    squared = parse_unit(
        "Unit: org.bluetooth.unit.acceleration.metres_per_seconds_squared",
        units,
    )

    assert length == UnitRef(identifier=metre, uuid=0x2701)
    assert cubic == UnitRef(identifier=density, uuid=0x2715)
    assert squared == UnitRef(identifier=acceleration, uuid=0x2713)


def test_exact_assigned_spelling_is_not_rewritten() -> None:
    kilometer = "org.bluetooth.unit.velocity.kilometer_per_minute"
    milliliter = "org.bluetooth.unit.transfer_rate.milliliter_per_kilogram_per_minute"
    units = {kilometer: 0x27BD, milliliter: 0x27B7}

    pace = parse_unit(f"Unit: {kilometer}", units)
    rate = parse_unit(f"Unit: {milliliter}", units)

    assert pace == UnitRef(identifier=kilometer, uuid=0x27BD)
    assert rate == UnitRef(identifier=milliliter, uuid=0x27B7)


def test_two_unit_identifiers_stay_unsupported() -> None:
    units = {
        "org.bluetooth.unit.mass.kilogram": 0x2702,
        "org.bluetooth.unit.volume.litre": 0x2714,
    }
    result = parse_unit(
        "If bit 5 of Flags field is set to 0,\n"
        "Unit: org.bluetooth.unit.mass.kilogram\n"
        "If bit 5 of Flags field is set to 1,\n"
        "Unit: org.bluetooth.unit.volume.litre",
        units,
    )

    assert isinstance(result, Unsupported)
    assert result.detail == "unit reference names more than one unit"


def test_category_mismatch_stays_unknown() -> None:
    units = {"org.bluetooth.unit.frequency.hertz": 0x2722}
    result = parse_unit("Unit: org.bluetooth.unit.hertz", units)

    assert isinstance(result, Unsupported)
    assert result.detail == "unknown unit org.bluetooth.unit.hertz"


def test_two_assigned_spellings_are_not_guessed() -> None:
    units = {
        "org.bluetooth.unit.example.meter_second": 1,
        "org.bluetooth.unit.example.metre_seconds": 2,
    }
    result = parse_unit("Unit: org.bluetooth.unit.example.metre_second", units)

    assert isinstance(result, Unsupported)
    assert result.detail == "ambiguous unit spelling org.bluetooth.unit.example.metre_second"
