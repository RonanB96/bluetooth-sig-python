"""Unit tests for the matching normaliser module."""

from __future__ import annotations

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.unit import parse_unit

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
