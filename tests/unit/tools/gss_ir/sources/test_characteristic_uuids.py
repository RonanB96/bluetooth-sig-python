"""Unit tests for one GSS source reader."""

from __future__ import annotations

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.characteristic_uuids import read_characteristic_records, read_characteristic_uuids


def _uuid_document() -> str:
    return """
uuids:
  - id: org.bluetooth.characteristic.gap.device_name
    name: Device Name
    uuid: "0x2A00"
  - id: org.bluetooth.characteristic.battery_level
    name: Battery Level
    uuid: "0x2A19"
  - id: org.bluetooth.characteristic.temperature
    name: Temperature
    uuid: "0x2A6E"
  - id: org.bluetooth.characteristic.temperature_range
    name: Temperature Range
    uuid: "0x2B10"
"""


def test_characteristic_uuid_reader_maps_the_pilot(unit_files: FakeFileTree) -> None:
    path = unit_files.write("characteristic_uuids.yaml", _uuid_document())
    table = read_characteristic_uuids(path)

    assert table["org.bluetooth.characteristic.battery_level"] == 0x2A19
    assert table["org.bluetooth.characteristic.temperature"] == 0x2A6E
    assert table["org.bluetooth.characteristic.temperature_range"] == 0x2B10


def test_characteristic_records_keep_the_display_name(unit_files: FakeFileTree) -> None:
    path = unit_files.write("characteristic_uuids.yaml", _uuid_document())
    records = read_characteristic_records(path)
    by_id = {record.identifier: record for record in records}

    assert len(records) == 4
    assert by_id["org.bluetooth.characteristic.gap.device_name"].name == "Device Name"
    assert by_id["org.bluetooth.characteristic.gap.device_name"].uuid == 0x2A00
    assert by_id["org.bluetooth.characteristic.battery_level"].name == "Battery Level"
