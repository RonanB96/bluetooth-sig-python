"""Tests for GATT descriptor normalisation and emission."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.gss_ir.descriptors import GattDescriptorSchema, normalise_descriptors
from tools.gss_ir.emission.descriptors import emit_descriptors
from tools.gss_ir.generate import generate_characteristics
from tools.gss_ir.sources import (
    GattDescriptor,
    GssSourceError,
    descriptor_directory,
    iter_descriptor_paths,
    read_descriptor,
    read_descriptors,
)
from tools.gss_ir.v1 import IR_VERSION, DocumentKind, SentinelMeaning, WireType, encode_ir

ROOT = Path(__file__).resolve().parents[4]
CCCD_IDENTIFIER = "org.bluetooth.descriptor.gatt.client_characteristic_configuration"
CCCD_UUID = 0x2902
CCCD_SOURCE = (
    "tools/gss_ir/descriptor_supplement/org.bluetooth.descriptor.gatt.client_characteristic_configuration.yaml"
)
USER_DESCRIPTION_UUID = 0x2901
VALID_RANGE_UUID = 0x2906
ES_CONFIGURATION_UUID = 0x290B
ES_MEASUREMENT_UUID = 0x290C
ES_TRIGGER_UUID = 0x290D
REQUIRED_UUIDS = {
    CCCD_UUID,
    USER_DESCRIPTION_UUID,
    VALID_RANGE_UUID,
    ES_CONFIGURATION_UUID,
    ES_MEASUREMENT_UUID,
    ES_TRIGGER_UUID,
}

_SERVER_CONFIGURATION_FIXTURE = """# Fixture: complete Server Characteristic Configuration layout.
descriptor:
  identifier: org.bluetooth.descriptor.gatt.server_characteristic_configuration
  name: Server Characteristic Configuration
  uuid: 0x2903
  description: |-
    Fixture two-octet configuration bits.
  structure:
    - field: Characteristic Configuration Bits
      type: boolean[16]
      size: "2"
      description: Fixture configuration bits.
  fields:
    - name: Characteristic Configuration Bits
      description: Fixture bits.
      values:
        - bit: "0"
          description: Broadcasts
        - bit: "1-15"
          description: RFU
"""


def _row_by_identifier(rows: tuple[GattDescriptor, ...], identifier: str) -> GattDescriptor:
    matches = [row for row in rows if row.identifier == identifier]
    assert len(matches) == 1
    return matches[0]


def _schema_by_uuid(schemas: tuple[GattDescriptorSchema, ...], uuid: int) -> GattDescriptorSchema:
    matches = [schema for schema in schemas if schema.uuid == uuid]
    assert len(matches) == 1
    return matches[0]


def _write_descriptor_ir(destination: Path, schemas: tuple[GattDescriptorSchema, ...]) -> None:
    directory = destination / f"generated/ir/{IR_VERSION}"
    directory.mkdir(parents=True, exist_ok=True)
    for schema in schemas:
        (directory / f"{schema.document.identifier}.json").write_bytes(encode_ir(schema.document))


def _copy_assigned_numbers(root: Path) -> None:
    (root / "bluetooth_sig").symlink_to(ROOT / "bluetooth_sig", target_is_directory=True)
    clang_dir = root / "btsig"
    clang_dir.mkdir()
    (clang_dir / ".clang-format").write_bytes((ROOT / "btsig" / ".clang-format").read_bytes())


def test_descriptor_source_joins_client_characteristic_configuration() -> None:
    rows = read_descriptors(ROOT)
    row = _row_by_identifier(rows, CCCD_IDENTIFIER)
    document = read_descriptor(ROOT / CCCD_SOURCE, source_path=CCCD_SOURCE)

    assert CCCD_SOURCE in {path.relative_to(ROOT).as_posix() for path in iter_descriptor_paths(ROOT)}
    assert document.identifier == CCCD_IDENTIFIER
    assert row.name == "Client Characteristic Configuration"
    assert row.uuid == CCCD_UUID


def test_required_chunk_descriptors_normalise_complete_layouts() -> None:
    schemas = normalise_descriptors(ROOT)
    assert {schema.uuid for schema in schemas} >= REQUIRED_UUIDS

    cccd = _schema_by_uuid(schemas, CCCD_UUID)
    assert cccd.document.fields[0].wire_type is WireType.BOOLEAN16
    assert {item.name for item in cccd.document.fields[0].enumerators} >= {"notification", "indication"}

    user = _schema_by_uuid(schemas, USER_DESCRIPTION_UUID)
    assert user.document.fields[0].wire_type is WireType.UTF8

    valid_range = _schema_by_uuid(schemas, VALID_RANGE_UUID)
    assert [field.wire_type for field in valid_range.document.fields] == [
        WireType.ATTACHED_CHARACTERISTIC,
        WireType.ATTACHED_CHARACTERISTIC,
    ]

    measurement = _schema_by_uuid(schemas, ES_MEASUREMENT_UUID)
    assert measurement.document.kind is DocumentKind.GATT_DESCRIPTOR
    flags = measurement.document.fields[0]
    assert flags.name == "flags"
    assert (flags.minimum, flags.maximum) == (0, 0)
    uncertainty = measurement.document.fields[-1]
    assert uncertainty.name == "measurement_uncertainty"
    assert uncertainty.sentinels[0].raw_value == 0xFF
    assert uncertainty.sentinels[0].meaning is SentinelMeaning.NOT_AVAILABLE

    trigger = _schema_by_uuid(schemas, ES_TRIGGER_UUID)
    assert trigger.document.fields[0].name == "condition"
    assert trigger.document.fields[-1].wire_type is WireType.ATTACHED_CHARACTERISTIC
    assert trigger.document.fields[-1].presence is not None
    assert trigger.document.fields[-1].presence.codes == (4, 5, 6, 7, 8, 9)

    configuration = _schema_by_uuid(schemas, ES_CONFIGURATION_UUID)
    assert configuration.document.fields[0].name == "trigger_logic"


def test_empty_descriptor_directory_has_no_typed_descriptors(tmp_path: Path) -> None:
    root = tmp_path / "root"
    descriptor_directory(root).mkdir(parents=True)
    _copy_assigned_numbers(root)

    assert read_descriptors(root) == ()
    assert normalise_descriptors(root) == ()


def test_descriptor_reader_rejects_filename_uuid_and_name_mismatch(tmp_path: Path) -> None:
    root = tmp_path / "root"
    source_dir = descriptor_directory(root)
    source_dir.mkdir(parents=True)
    _copy_assigned_numbers(root)
    production = (ROOT / CCCD_SOURCE).read_text(encoding="utf-8")
    source_dir.joinpath("org.bluetooth.descriptor.gatt.server_characteristic_configuration.yaml").write_text(
        production, encoding="utf-8"
    )

    with pytest.raises(GssSourceError, match="does not match filename stem"):
        read_descriptors(root)

    source_dir.joinpath("org.bluetooth.descriptor.gatt.server_characteristic_configuration.yaml").unlink()
    source_dir.joinpath(f"{CCCD_IDENTIFIER}.yaml").write_text(
        production.replace("uuid: 0x2902", "uuid: 0x2903"), encoding="utf-8"
    )
    with pytest.raises(GssSourceError, match="does not match assigned UUID"):
        normalise_descriptors(root)

    source_dir.joinpath(f"{CCCD_IDENTIFIER}.yaml").write_text(
        production.replace("name: Client Characteristic Configuration", "name: Client Configuration"),
        encoding="utf-8",
    )
    with pytest.raises(GssSourceError, match="does not match assigned name"):
        normalise_descriptors(root)


def test_generate_writes_validated_descriptor_ir(tmp_path: Path) -> None:
    generated = generate_characteristics(
        ROOT / "tools/gss_ir/characteristics.json",
        root=ROOT,
        output_root=tmp_path,
    )
    relative = "generated/ir/1/org.bluetooth.descriptor.es_measurement.json"
    measurement = _schema_by_uuid(normalise_descriptors(ROOT), ES_MEASUREMENT_UUID)

    assert encode_ir(measurement.document) == generated[relative]


def test_descriptor_emission_is_deterministic_and_table_driven(tmp_path: Path) -> None:
    schemas = normalise_descriptors(ROOT)
    first_root = tmp_path / "first"
    second_root = tmp_path / "second"
    _write_descriptor_ir(first_root, schemas)
    _write_descriptor_ir(second_root, schemas)
    first = emit_descriptors(
        documents=tuple(schema.document for schema in schemas),
        root=ROOT,
        output_root=first_root,
        command="python -m tools.gss_ir.emit_cpp",
    )
    second = emit_descriptors(
        documents=tuple(schema.document for schema in schemas),
        root=ROOT,
        output_root=second_root,
        command="python -m tools.gss_ir.emit_cpp",
    )

    assert first == second
    source = first["btsig/generated/descriptors/src/descriptors.c"].decode()
    header = first["btsig/generated/descriptors/include/btsig/descriptors/descriptors.h"].decode()
    cccd = first[
        "btsig/generated/descriptors/client_characteristic_configuration/"
        "include/btsig/descriptors/client_characteristic_configuration.h"
    ].decode()
    valid_range = first["btsig/generated/descriptors/valid_range/include/btsig/descriptors/valid_range.h"].decode()
    assert f"0x{CCCD_UUID:04X}" in source
    assert "btsig_gatt_descriptor_by_uuid" in header
    assert "btsig_decode_gatt_descriptor" in header
    assert "btsig_encode_gatt_descriptor" in header
    assert "btsig_encode_gatt_descriptor_sentinel" in header
    assert "btsig_uuid_as_uuid16" in source
    assert "static bool uuid_as_uuid16" not in source
    assert "notification" in cccd
    assert "btsig_scalar_value" in valid_range
    assert "btsig_gatt_descriptor_valid_range" in source
    cmake = first["btsig/generated/descriptors/client_characteristic_configuration/CMakeLists.txt"].decode()
    kconfig = first["btsig/generated/descriptors/client_characteristic_configuration/Kconfig"].decode()
    index = first["btsig/generated/descriptors/Kconfig"].decode()
    assert "CONFIG_BTSIG_DESC_CLIENT_CHARACTERISTIC_CONFIGURATION" in cmake
    assert "config BTSIG_DESC_CLIENT_CHARACTERISTIC_CONFIGURATION" in kconfig
    assert "default y if BTSIG_HOST_CATALOGUE" in kconfig
    assert 'rsource "client_characteristic_configuration/Kconfig"' in index
    assert "CONFIG_BTSIG_DESC_CLIENT_CHARACTERISTIC_CONFIGURATION" in source


def test_second_complete_descriptor_emits_without_generator_change(tmp_path: Path) -> None:
    root = tmp_path / "root"
    source_dir = descriptor_directory(root)
    source_dir.mkdir(parents=True)
    _copy_assigned_numbers(root)
    production = (ROOT / CCCD_SOURCE).read_text(encoding="utf-8")
    source_dir.joinpath(f"{CCCD_IDENTIFIER}.yaml").write_text(production, encoding="utf-8")
    source_dir.joinpath("org.bluetooth.descriptor.gatt.server_characteristic_configuration.yaml").write_text(
        _SERVER_CONFIGURATION_FIXTURE, encoding="utf-8"
    )

    schemas = normalise_descriptors(root)
    emitted_root = tmp_path / "emitted"
    _write_descriptor_ir(emitted_root, schemas)
    emitted = emit_descriptors(
        documents=tuple(schema.document for schema in schemas),
        root=root,
        output_root=emitted_root,
        command="python -m tools.gss_ir.emit_cpp",
    )
    source = emitted["btsig/generated/descriptors/src/descriptors.c"].decode()

    assert {schema.uuid for schema in schemas} >= {CCCD_UUID, 0x2903}
    assert "0x2903" in source
    assert "btsig_gatt_descriptor_server_characteristic_configuration" in source
