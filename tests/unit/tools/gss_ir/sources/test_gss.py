"""Unit tests for one GSS source reader."""

from __future__ import annotations

import pytest

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.ad import read_ad_type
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


def test_gss_reader_keeps_nested_field_tables(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "org.bluetooth.characteristic.csc_measurement.yaml",
        """
characteristic:
  identifier: org.bluetooth.characteristic.csc_measurement
  name: CSC Measurement
  description: CSC.
  structure:
    - field: Wheel Revolution Data
      type: struct
      size: "6"
      description: See the nested table.
  fields:
    - name: Wheel Revolution Data
      description: The structure of this field is defined below.
      values:
        - field: Cumulative Wheel Revolutions
          data_type: uint32
          size: "4"
          description: Unitless
        - field: Last Wheel Event Time
          data_type: uint16
          size: "2"
          description: Time
""",
    )
    characteristic = read_characteristic(path, source_path=path.name)
    nested = characteristic.nested_structures[0]

    assert nested.name == "Wheel Revolution Data"
    assert [field.field for field in nested.fields] == [
        "Cumulative Wheel Revolutions",
        "Last Wheel Event Time",
    ]
    assert nested.fields[0].type_text == "uint32"
    assert characteristic.value_tables == ()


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


def _ad_document(*, value: str = "0x7E", structure: str | None = None) -> str:
    fields = (
        "\n".join(
            (
                "    - field: Flag",
                "      type: uint8",
                '      size: "1"',
                "      description: Sample.",
            )
        )
        if structure is None
        else structure
    )
    return "\n".join(
        (
            "ad_type:",
            "  identifier: org.bluetooth.ad_type.sample_signal",
            "  name: Sample Signal",
            f"  value: {value}",
            "  description: Sample.",
            "  structure:",
            fields,
        )
    )


def test_ad_type_reader_shares_one_field(unit_files: FakeFileTree) -> None:
    path = unit_files.write("org.bluetooth.ad_type.sample_signal.yaml", _ad_document())

    ad_type = read_ad_type(path, source_path=path.name)

    assert ad_type.identifier == "org.bluetooth.ad_type.sample_signal"
    assert ad_type.name == "Sample Signal"
    assert ad_type.value == 0x7E
    assert ad_type.fields[0].field == "Flag"
    assert ad_type.fields[0].type_text == "uint8"


def test_ad_type_reader_rejects_a_characteristic_document(unit_files: FakeFileTree) -> None:
    path = unit_files.write("org.bluetooth.ad_type.sample_signal.yaml", "characteristic: {}\n")

    with pytest.raises(GssSourceError, match="has no ad_type mapping"):
        read_ad_type(path, source_path=path.name)


def test_ad_type_reader_rejects_a_value_outside_one_octet(unit_files: FakeFileTree) -> None:
    path = unit_files.write("org.bluetooth.ad_type.sample_signal.yaml", _ad_document(value="0x100"))

    with pytest.raises(GssSourceError, match="outside the 8-bit range"):
        read_ad_type(path, source_path=path.name)


def test_ad_type_reader_rejects_an_empty_structure(unit_files: FakeFileTree) -> None:
    path = unit_files.write("org.bluetooth.ad_type.sample_signal.yaml", _ad_document(structure=""))

    with pytest.raises(GssSourceError, match="has no structure"):
        read_ad_type(path, source_path=path.name)
