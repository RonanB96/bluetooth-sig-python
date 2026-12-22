"""Tests for service membership normalisation and emission."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.emission.service_membership import emit_service_membership
from tools.gss_ir.service_membership import normalise_service_membership
from tools.gss_ir.sources import (
    battery_service_table_path,
    iter_permitted_characteristics_paths,
    read_battery_service_table_3_1_names,
    read_characteristic_records,
    read_permitted_characteristics,
)

ROOT = Path(__file__).resolve().parents[4]
_CHARACTERISTIC_UUIDS = ROOT / "bluetooth_sig/assigned_numbers/uuids/characteristic_uuids.yaml"


def test_service_uuid_rows_include_uuid_name_and_id() -> None:
    tables = normalise_service_membership(ROOT)

    assert all(left.uuid < right.uuid for left, right in zip(tables.services, tables.services[1:], strict=False))
    assert any(
        row.uuid == 0x181A
        and row.name == "Environmental Sensing"
        and row.identifier == "org.bluetooth.service.environmental_sensing"
        for row in tables.services
    )
    assert any(
        row.uuid == 0x180F and row.name == "Battery" and row.identifier == "org.bluetooth.service.battery_service"
        for row in tables.services
    )


def test_membership_tables_cover_yaml_rows_and_battery_table_3_1() -> None:
    tables = normalise_service_membership(ROOT)
    memberships = {row.service_identifier: row for row in tables.memberships}
    characteristics = {record.identifier: record for record in read_characteristic_records(_CHARACTERISTIC_UUIDS)}
    by_name = {record.name: record.identifier for record in characteristics.values()}

    for path in iter_permitted_characteristics_paths(ROOT):
        for row in read_permitted_characteristics(path):
            emitted = {item.identifier for item in memberships[row.service].characteristics}
            assert set(row.characteristics) == emitted
    assert memberships["org.bluetooth.service.cooking_zone"].service_uuid is None

    battery_names = read_battery_service_table_3_1_names(battery_service_table_path(ROOT))
    battery = {item.identifier for item in memberships["org.bluetooth.service.battery_service"].characteristics}
    assert {by_name[name] for name in battery_names} == battery
    assert "org.bluetooth.characteristic.battery_level" in battery
    ess = {item.identifier for item in memberships["org.bluetooth.service.environmental_sensing"].characteristics}
    assert "org.bluetooth.characteristic.temperature" in ess
    assert "org.bluetooth.characteristic.humidity" in ess
    assert "org.bluetooth.characteristic.pressure" in ess
    assert "org.bluetooth.characteristic.battery_level_status" in battery
    assert "org.bluetooth.characteristic.co2_concentration" not in ess
    assert "org.bluetooth.characteristic.voc_concentration" not in ess


def test_service_membership_emission_is_deterministic_and_contains_source_rows(tmp_path: Path) -> None:
    first = emit_service_membership(
        root=ROOT, output_root=tmp_path / "first", command="python -m tools.gss_ir.emit_cpp"
    )
    second = emit_service_membership(
        root=ROOT, output_root=tmp_path / "second", command="python -m tools.gss_ir.emit_cpp"
    )
    source = first["btsig/generated/service_membership/src/service_membership.c"].decode()
    header = first["btsig/generated/service_membership/include/btsig/service_membership/service_membership.h"].decode()

    assert first == second
    assert "btsig_service_permits_characteristic" in header
    assert "org.bluetooth.service.environmental_sensing" in source
    assert "org.bluetooth.characteristic.temperature" in source
    for path in iter_permitted_characteristics_paths(ROOT):
        for row in read_permitted_characteristics(path):
            assert row.service in source
            for identifier in row.characteristics:
                assert identifier in source
    for name in read_battery_service_table_3_1_names(battery_service_table_path(ROOT)):
        identifier = next(
            record.identifier for record in read_characteristic_records(_CHARACTERISTIC_UUIDS) if record.name == name
        )
        assert identifier in source
