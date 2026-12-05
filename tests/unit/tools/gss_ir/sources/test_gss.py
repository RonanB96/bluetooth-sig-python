"""Unit tests for one GSS source reader."""

from __future__ import annotations

import pytest

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.errors import GssSourceError
from tools.gss_ir.sources.gss import read_characteristic


def test_gss_reader_keeps_raw_temperature_strings(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "org.bluetooth.characteristic.temperature.yaml",
        """
characteristic:
  identifier: org.bluetooth.characteristic.temperature
  name: Temperature
  description: Temperature.
  structure:
    - field: Temperature
      type: sint16
      size: "2"
      description: "Represented values: M = 1, d = -2, b = 0"
""",
    )
    characteristic = read_characteristic(path, source_path=path.name)
    field = characteristic.fields[0]

    assert characteristic.identifier == "org.bluetooth.characteristic.temperature"
    assert field.field == "Temperature"
    assert field.type_text == "sint16"
    assert field.size == "2"
    assert "M = 1, d = -2, b = 0" in field.description


def test_gss_reader_keeps_plain_off_as_text(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "org.bluetooth.characteristic.example.yaml",
        "\n".join(
            (
                "characteristic:",
                "  identifier: org.bluetooth.characteristic.example",
                "  name: Example",
                "  description: Example",
                "  structure:",
                "    - field: State",
                "      type: uint8",
                '      size: "1"',
                "      description: See the table.",
                "  fields:",
                "    - name: State",
                "      description: The values of this field are defined below.",
                "      values:",
                '        - value: "0x33"',
                "          description: Off",
                '        - value: "0x55"',
                "          description: On",
            )
        ),
    )

    characteristic = read_characteristic(path, source_path=path.name)

    assert [entry.description for entry in characteristic.value_tables[0].entries] == ["Off", "On"]


def test_gss_reader_rejects_a_yaml_boolean_description(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "org.bluetooth.characteristic.example.yaml",
        "\n".join(
            (
                "characteristic:",
                "  identifier: org.bluetooth.characteristic.example",
                "  name: Example",
                "  description: Example",
                "  structure:",
                "    - field: State",
                "      type: uint8",
                '      size: "1"',
                "      description: true",
            )
        ),
    )

    with pytest.raises(GssSourceError, match="description must be text"):
        read_characteristic(path, source_path=path.name)


def test_gss_reader_keeps_raw_enumeration_entries(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "org.bluetooth.characteristic.temperature_type.yaml",
        """
characteristic:
  identifier: org.bluetooth.characteristic.temperature_type
  name: Temperature Type
  description: Temperature type.
  structure:
    - field: Temperature Type
      type: uint8
      size: "1"
      description: See the table.
  fields:
    - name: Temperature Type Description
      values:
        - value: "0"
          description: Unspecified
        - value: "1"
          description: Armpit
""",
    )
    characteristic = read_characteristic(path, source_path=path.name)
    table = characteristic.value_tables[0]
    entry = table.entries[1]

    assert table.name == "Temperature Type Description"
    assert entry.kind == "value"
    assert entry.raw == "1"
    assert entry.description == "Armpit"
