"""Unit tests for one GSS source reader."""

from __future__ import annotations

import pytest

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.dp import read_device_properties
from tools.gss_ir.sources.errors import GssSourceError


def test_device_property_reader_names_characteristics(unit_files: FakeFileTree) -> None:
    unit_files.write(
        "org.bluetooth.property.wind_chill.yaml",
        """
property:
  identifier: org.bluetooth.property.wind_chill
  name: Wind Chill
  group: org.bluetooth.property_group.environmental
  characteristic: org.bluetooth.characteristic.wind_chill
""",
    )
    unit_files.write(
        "org.bluetooth.property.subsensor_weights_5.yaml",
        """
property:
  identifier: org.bluetooth.property.subsensor_weights_5
  name: Subsensor Weights
  group: org.bluetooth.property_group.environmental
  characteristic:
    - org.bluetooth.characteristic.percentage_8_steps
    - org.bluetooth.characteristic.percentage_8
""",
    )
    properties = read_device_properties(unit_files.root)
    by_id = {prop.identifier: prop for prop in properties}

    assert by_id["org.bluetooth.property.wind_chill"].characteristics == ("org.bluetooth.characteristic.wind_chill",)
    assert by_id["org.bluetooth.property.subsensor_weights_5"].characteristics == (
        "org.bluetooth.characteristic.percentage_8_steps",
        "org.bluetooth.characteristic.percentage_8",
    )


def test_device_property_reader_rejects_a_missing_characteristic(unit_files: FakeFileTree) -> None:
    document = "\n".join(
        (
            "property:",
            "  identifier: org.bluetooth.property.example",
            "  name: Example",
            "  group: org.bluetooth.property_group.example",
        )
    )
    unit_files.write("org.bluetooth.property.example.yaml", document)

    with pytest.raises(GssSourceError) as error:
        read_device_properties(unit_files.root)

    assert "characteristic" in error.value.detail
