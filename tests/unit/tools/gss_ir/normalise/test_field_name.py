"""Unit tests for the matching normaliser module."""

from __future__ import annotations

import pytest

from tools.gss_ir.normalise.field_name import parse_field_name
from tools.gss_ir.normalise.result import Unsupported


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("Instantaneous Speed", "instantaneous_speed"),
        ("Location - Latitude", "location_latitude"),
        (
            "Blood Pressure Measurement Compound Value - Systolic (mmHg)",
            "blood_pressure_measurement_compound_value_systolic",
        ),
        ("Minimum Temperature", "minimum_temperature"),
        ("CO\\textsubscript{2} Concentration", "co2_concentration"),
        ("VOC Concentration", "voc_concentration"),
    ],
)
def test_field_name_sentences(label: str, expected: str) -> None:
    assert parse_field_name(label) == expected


def test_field_name_rejects_an_empty_label() -> None:
    result = parse_field_name("(mmHg)")

    assert isinstance(result, Unsupported)
    assert result.rule == "field_name"
