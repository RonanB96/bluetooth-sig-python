"""Unit tests for one GSS source reader."""

from __future__ import annotations

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.unit_uuids import read_unit_uuids


def test_unit_uuid_reader_maps_celsius_and_percentage(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "units.yaml",
        """
uuids:
  - id: org.bluetooth.unit.thermodynamic_temperature.degree_celsius
    uuid: "0x272F"
  - id: org.bluetooth.unit.percentage
    uuid: "0x27AD"
""",
    )
    table = read_unit_uuids(path)

    assert table["org.bluetooth.unit.thermodynamic_temperature.degree_celsius"] == 0x272F
    assert table["org.bluetooth.unit.percentage"] == 0x27AD
