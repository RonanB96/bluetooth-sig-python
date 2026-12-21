"""Tests for Service Data remainder normalisation and emission."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.gss_ir.emission.service_data import emit_service_data
from tools.gss_ir.service_data import ServiceDataRemainderSchema, normalise_service_data
from tools.gss_ir.sources import (
    GssSourceError,
    ServiceDataRemainder,
    iter_service_data_remainder_paths,
    read_service_data,
    read_service_data_remainders,
    service_data_directory,
)
from tools.gss_ir.v1 import WireType

ROOT = Path(__file__).resolve().parents[4]
ESS_IDENTIFIER = "org.bluetooth.service.environmental_sensing"
ESS_UUID = 0x181A
ESS_SOURCE = "tools/gss_ir/service_data/org.bluetooth.service.environmental_sensing.yaml"
HEART_RATE_IDENTIFIER = "org.bluetooth.service.heart_rate"
HEART_RATE_UUID = 0x180D

# Fixture remainder used only to prove a second complete assigned-service file
# needs no generator or example change. Heart Rate Profile remainder text is
# not authored in the production source set.
_HEART_RATE_FIXTURE = """# Fixture: complete flags remainder for table-driven emission only.
service_data:
  identifier: org.bluetooth.service.heart_rate
  name: Heart Rate
  uuid: 0x180D
  description: |-
    Fixture Service Data remainder with a complete flags layout.
  structure:
    - field: Fixture Flags
      type: boolean[8]
      size: "1"
      description: Fixture flags used only by this emission test.
  fields:
    - name: Fixture Flags
      description: Fixture flags used only by this emission test.
      values:
        - bit: "0"
          description: First fixture flag.
        - bit: "1-7"
          description: RFU
"""


def _row_by_identifier(rows: tuple[ServiceDataRemainder, ...], identifier: str) -> ServiceDataRemainder:
    matches = [row for row in rows if row.identifier == identifier]
    assert len(matches) == 1
    return matches[0]


def _schema_by_uuid(schemas: tuple[ServiceDataRemainderSchema, ...], uuid: int) -> ServiceDataRemainderSchema:
    matches = [schema for schema in schemas if schema.uuid == uuid]
    assert len(matches) == 1
    return matches[0]


def _copy_assigned_numbers(root: Path) -> None:
    (root / "bluetooth_sig").symlink_to(ROOT / "bluetooth_sig", target_is_directory=True)
    clang_dir = root / "btsig"
    clang_dir.mkdir()
    (clang_dir / ".clang-format").write_bytes((ROOT / "btsig" / ".clang-format").read_bytes())


def _fixture_root(tmp_path: Path) -> Path:
    root = tmp_path / "root"
    remainder_dir = root / "tools" / "gss_ir" / "service_data"
    remainder_dir.mkdir(parents=True)
    _copy_assigned_numbers(root)
    production = (ROOT / ESS_SOURCE).read_text(encoding="utf-8")
    remainder_dir.joinpath(f"{ESS_IDENTIFIER}.yaml").write_text(production, encoding="utf-8")
    remainder_dir.joinpath(f"{HEART_RATE_IDENTIFIER}.yaml").write_text(_HEART_RATE_FIXTURE, encoding="utf-8")
    return root


def test_remainder_source_joins_environmental_sensing_uuid() -> None:
    rows = read_service_data_remainders(ROOT)
    row = _row_by_identifier(rows, ESS_IDENTIFIER)
    document = read_service_data(ROOT / ESS_SOURCE, source_path=ESS_SOURCE)

    assert ESS_SOURCE in {path.relative_to(ROOT).as_posix() for path in iter_service_data_remainder_paths(ROOT)}
    assert document.identifier == ESS_IDENTIFIER
    assert row.name == "Environmental Sensing"
    assert row.uuid == ESS_UUID
    assert [(field.field, field.type_text, field.size) for field in row.fields] == [
        ("Change Index", "uint16", "2"),
    ]


def test_normalised_ess_remainder_is_one_uint16_change_index() -> None:
    schema = _schema_by_uuid(normalise_service_data(ROOT), ESS_UUID)

    assert schema.identifier == ESS_IDENTIFIER
    assert schema.document.uuid == ESS_UUID
    assert [(field.name, field.wire_type) for field in schema.document.fields] == [
        ("change_index", WireType.UINT16),
    ]
    assert schema.document.fields[0].unit is None
    assert schema.document.fields[0].enumerators == ()


def test_empty_service_data_directory_has_no_typed_remainders(tmp_path: Path) -> None:
    root = tmp_path / "root"
    service_data_directory(root).mkdir(parents=True)
    _copy_assigned_numbers(root)

    assert read_service_data_remainders(root) == ()
    assert normalise_service_data(root) == ()


def test_remainder_reader_rejects_filename_mismatch_and_duplicate_uuid(tmp_path: Path) -> None:
    root = tmp_path / "root"
    remainder_dir = service_data_directory(root)
    remainder_dir.mkdir(parents=True)
    production = (ROOT / ESS_SOURCE).read_text(encoding="utf-8")
    remainder_dir.joinpath("org.bluetooth.service.heart_rate.yaml").write_text(production, encoding="utf-8")

    with pytest.raises(GssSourceError, match="does not match filename stem"):
        read_service_data_remainders(root)

    remainder_dir.joinpath("org.bluetooth.service.heart_rate.yaml").unlink()
    remainder_dir.joinpath(f"{ESS_IDENTIFIER}.yaml").write_text(production, encoding="utf-8")
    duplicate = production.replace(ESS_IDENTIFIER, "org.bluetooth.service.battery_service").replace(
        "Environmental Sensing", "Battery"
    )
    remainder_dir.joinpath("org.bluetooth.service.battery_service.yaml").write_text(duplicate, encoding="utf-8")

    with pytest.raises(GssSourceError, match="duplicate UUID"):
        read_service_data_remainders(root)


def test_service_data_emission_is_deterministic_and_table_driven(tmp_path: Path) -> None:
    first = emit_service_data(root=ROOT, output_root=tmp_path / "first", command="python -m tools.gss_ir.emit_cpp")
    second = emit_service_data(root=ROOT, output_root=tmp_path / "second", command="python -m tools.gss_ir.emit_cpp")

    assert first == second
    source = first["btsig/generated/service_data/src/service_data.c"].decode()
    header = first["btsig/generated/service_data/include/btsig/service_data/service_data.h"].decode()
    remainder = first[
        "btsig/generated/service_data/environmental_sensing_service_data/include/btsig/service_data/"
        "environmental_sensing_service_data.h"
    ].decode()
    assert f"0x{ESS_UUID:04X}" in source
    assert "btsig_service_data_remainder_descriptor" in header
    assert "btsig_decode_service_data_remainder" in header
    assert "btsig_encode_service_data_remainder" in header
    assert "uint16_t change_index;" in remainder
    assert "btsig_service_data_remainder_descriptor_environmental_sensing_service_data" in source


def test_second_complete_remainder_emits_without_generator_change(tmp_path: Path) -> None:
    root = _fixture_root(tmp_path)
    schemas = normalise_service_data(root)
    emitted = emit_service_data(root=root, output_root=tmp_path / "emitted", command="python -m tools.gss_ir.emit_cpp")
    source = emitted["btsig/generated/service_data/src/service_data.c"].decode()
    heart_rate = emitted[
        "btsig/generated/service_data/heart_rate_service_data/include/btsig/service_data/heart_rate_service_data.h"
    ].decode()

    assert {schema.uuid for schema in schemas} >= {ESS_UUID, HEART_RATE_UUID}
    assert _schema_by_uuid(schemas, HEART_RATE_UUID).identifier == HEART_RATE_IDENTIFIER
    assert f"0x{ESS_UUID:04X}" in source
    assert f"0x{HEART_RATE_UUID:04X}" in source
    assert "btsig_service_data_remainder_descriptor_heart_rate_service_data" in source
    assert "fixture_flags" in heart_rate
    assert "not emitted yet" not in source
