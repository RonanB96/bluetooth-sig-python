"""Unit tests for the retained Battery Service Table 3.1 reader."""

from __future__ import annotations

import pytest

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.battery_service import read_battery_service_table_3_1_names
from tools.gss_ir.sources.errors import GssSourceError


def test_battery_service_table_reads_characteristic_names(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "battery_service_1_1_table_3_1.txt",
        "# citation\nBattery Level\nBattery Level Status\n",
    )

    assert read_battery_service_table_3_1_names(path) == ("Battery Level", "Battery Level Status")


def test_battery_service_table_rejects_a_descriptor_row(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "battery_service_1_1_table_3_1.txt",
        "Battery Level\nBattery Level descriptor: Characteristic Presentation Format descriptor\n",
    )

    with pytest.raises(GssSourceError, match="descriptor"):
        read_battery_service_table_3_1_names(path)


def test_battery_service_table_rejects_an_empty_list(unit_files: FakeFileTree) -> None:
    path = unit_files.write("battery_service_1_1_table_3_1.txt", "# only comments\n")

    with pytest.raises(GssSourceError, match="no Battery Service characteristic names"):
        read_battery_service_table_3_1_names(path)
