"""Packed-word contract and compiled generated-code integration checks."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools.gss_ir.emit_cpp import emit_characteristics
from tools.gss_ir.normalise import Unsupported, normalise_identifier
from tools.gss_ir.normalise.assemble import _build_fields, _resolve_value_table, _value_tables
from tools.gss_ir.normalise.named_values import apply_named_values
from tools.gss_ir.normalise.wire_type import implicit_raw_domain, parse_wire_type
from tools.gss_ir.sources.gss import GssField, GssNamedValue, GssValueTable, read_characteristic
from tools.gss_ir.v1 import (
    Enumerator,
    IrDocument,
    Provenance,
    ScalarField,
    ValueSet,
    WireType,
    encode_ir,
)

ROOT = Path(__file__).resolve().parents[4]
PROMOTED = ("body_composition_feature", "cycling_power_feature", "weight_scale_feature")


def test_enhanced_blood_pressure_cross_document_table() -> None:
    path = ROOT / "bluetooth_sig/gss/org.bluetooth.characteristic.enhanced_blood_pressure_measurement.yaml"
    source = read_characteristic(path, source_path=path.relative_to(ROOT).as_posix())
    raw = next(field for field in source.fields if field.field == "Measurement Status")
    tables = _value_tables(source.value_tables)
    assert not isinstance(tables, Unsupported)
    table = _resolve_value_table(raw, tables, frozenset(tables), identifier=source.identifier, root=ROOT)
    target = ROOT / "bluetooth_sig/gss/org.bluetooth.characteristic.blood_pressure_measurement.yaml"
    expected = read_characteristic(target, source_path=target.relative_to(ROOT).as_posix())
    assert table == next(item for item in expected.value_tables if item.name == "Measurement Status")


def _table(group: str = "Mode\n0b000 = Idle\n0b010 = Active\n0b101 = Complete\n6-7 = RFU") -> GssValueTable:
    return GssValueTable(
        name="Word",
        entries=(
            GssNamedValue(kind="bit", raw="0", description="Enabled"),
            GssNamedValue(kind="bit", raw="1-3", description=group),
            GssNamedValue(kind="bit", raw="4-7", description="RFU"),
        ),
    )


def _fields(table: GssValueTable) -> tuple[ScalarField, ...] | Unsupported:
    built = apply_named_values(
        ScalarField(
            name="word",
            wire_type=WireType.BOOLEAN8,
            minimum=0,
            maximum=255,
            description="Packed word field documentation.",
        ),
        table,
    )
    assert isinstance(built, (tuple, Unsupported))
    return built


def _document(name: str, uuid: int, fields: tuple[ScalarField, ...]) -> IrDocument:
    identifier = f"org.bluetooth.characteristic.{name}"
    return IrDocument(
        schema_version=1,
        identifier=identifier,
        uuid=uuid,
        provenance=Provenance(source_path="abstract packed contract", source_identifier=identifier),
        fields=fields,
    )


@pytest.mark.parametrize(
    ("name", "table_name", "group", "expected"),
    [
        ("battery_level_status", "Power State", "battery_charge_state", [0, 1, 2, 3]),
        ("battery_level_status", "Power State", "charging_type", [0, 1, 2, 3, 4]),
        ("battery_level_status", "Power State", "charging_fault_reason", [1, 2, 4]),
        ("elapsed_time", "Flags", "time_resolution", [0, 1, 2, 3]),
        ("body_composition_feature", "Body Composition Feature", "weight_measurement_resolution", list(range(8))),
        ("weight_scale_feature", "Weight Scale Feature", "height_measurement_resolution", [0, 1, 2, 3]),
    ],
)
def test_source_group_codes_match_the_yaml(name: str, table_name: str, group: str, expected: list[int]) -> None:
    path = ROOT / f"bluetooth_sig/gss/org.bluetooth.characteristic.{name}.yaml"
    characteristic = read_characteristic(path, source_path=path.relative_to(ROOT).as_posix())
    table = next(item for item in characteristic.value_tables if item.name == table_name)
    result = apply_named_values(
        ScalarField(name="word", wire_type=WireType.BOOLEAN32, minimum=0, maximum=0xFFFFFFFF), table
    )
    assert isinstance(result, tuple)
    field = next(item for item in result if item.name == group)
    assert [item.value for item in field.enumerators] == expected
    assert field.value_set is (ValueSet.FLAGS if group == "charging_fault_reason" else ValueSet.ENUMERATION)


@pytest.mark.parametrize(
    ("name", "tables"),
    [
        (
            "battery_level_status",
            {
                "Power State": ((1, 2), (3, 2), (5, 2), (7, 2), (9, 3), (12, 3), (15, 1)),
                "Additional Status": ((0, 2), (3, 5)),
            },
        ),
        ("blood_pressure_record", {"Segmentation Header": ((2, 6),)}),
        ("body_composition_feature", {"Body Composition Feature": ((11, 4), (15, 3), (18, 14))}),
        ("cycling_power_feature", {"Cycling Power Feature": ((20, 2), (22, 10))}),
        ("cycling_power_vector", {"Flags": ((4, 2), (6, 2))}),
        ("elapsed_time", {"Flags": ((2, 2), (6, 2))}),
        ("location_and_speed", {"Flags": ((7, 2), (10, 2), (13, 3))}),
        ("navigation", {"Flags": ((3, 2), (9, 7))}),
        ("position_quality", {"Flags": ((7, 2), (9, 7))}),
        ("weight_scale_feature", {"Weight Scale Feature": ((3, 4), (7, 3), (10, 22))}),
    ],
)
def test_all_source_packed_tables_pass_before_later_gaps(
    name: str,
    tables: dict[str, tuple[tuple[int, int], ...]],
) -> None:
    path = ROOT / f"bluetooth_sig/gss/org.bluetooth.characteristic.{name}.yaml"
    characteristic = read_characteristic(path, source_path=path.relative_to(ROOT).as_posix())
    for table_name, expected in tables.items():
        raw = next(field for field in characteristic.fields if field.field == table_name)
        wire = parse_wire_type(raw.type_text)
        assert not isinstance(wire, Unsupported)
        domain = implicit_raw_domain(wire)
        assert domain is not None
        table = next(table for table in characteristic.value_tables if table.name == table_name)
        result = apply_named_values(
            ScalarField(name="word", wire_type=wire, minimum=domain[0], maximum=domain[1]),
            table,
        )
        assert isinstance(result, tuple)
        assert tuple((field.bit_offset, field.bit_width) for field in result[1:]) == expected
        encode_ir(_document("source_table_contract", 1, result))


def test_compiled_generated_packed_characteristics(tmp_path: Path) -> None:
    """Exercise production normaliser, IR, emitter, shared runtime and generated wrappers."""
    ir = tmp_path / "generated/ir/1"
    ir.mkdir(parents=True)
    for name in (
        *PROMOTED,
        "glucose_feature",
        "contact_status_8",
        "pushbutton_status_8",
        "esl_address",
        "report_map",
        "media_player_name",
        "preferred_units",
        "heart_rate_measurement",
    ):
        document = normalise_identifier(f"org.bluetooth.characteristic.{name}")
        assert not isinstance(document, Unsupported)
        (ir / f"{document.identifier}.json").write_bytes(encode_ir(document))
    fields = _fields(_table())
    assert not isinstance(fields, Unsupported)
    head = ScalarField(name="head", wire_type=WireType.UINT8, minimum=0, maximum=255)
    tail = ScalarField(name="tail", wire_type=WireType.SINT8, minimum=-128, maximum=127)
    abstract = _document("packed_contract", 1, (head, *fields, tail))
    wide = _document(
        "wide_contract",
        2,
        (
            ScalarField(
                name="word",
                wire_type=WireType.UINT48,
                minimum=0,
                maximum=(1 << 48) - 1,
                enumerators=(Enumerator(name="enabled", value=1 << 32),),
                value_set=ValueSet.FLAGS,
            ),
            ScalarField(
                name="payload", wire_type=WireType.UINT32, minimum=0, maximum=0xFFFFFFFF, bit_offset=0, bit_width=32
            ),
            ScalarField(
                name="reserved", wire_type=WireType.UINT16, minimum=0, maximum=0x7FFF, bit_offset=33, bit_width=15
            ),
            head,
        ),
    )
    array_fields = _build_fields(
        (
            GssField(field="Count", type_text="uint8", size="1", description=""),
            GssField(field="Codes", type_text="uint32[Count]", size="Count * 4", description=""),
            GssField(field="Values", type_text="sint16 [0\u20139]", size="0\u201318", description=""),
        ),
        {},
        root=ROOT,
        units={},
        stack=frozenset(),
        identifier="org.bluetooth.characteristic.array_contract",
        defined=frozenset(),
    )
    assert not isinstance(array_fields, Unsupported)
    for document in (abstract, wide, _document("array_contract", 3, array_fields)):
        (ir / f"{document.identifier}.json").write_bytes(encode_ir(document))
    emitted = emit_characteristics(ROOT / "tools/gss_ir/characteristics.json", root=ROOT, output_root=tmp_path)
    includes = [ROOT / f"btsig/modules/{module}/include" for module in ("codec", "schema", "types", "wire")]
    includes.extend([ROOT / "btsig/modules/wire/src", tmp_path / "btsig/generated/packed_contract/src"])
    includes.extend(sorted((tmp_path / "btsig/generated").glob("*/include")))
    sources = [ROOT / "tests/integration/btsig/modules/codec/packed_groups_probe.c"]
    sources.extend(sorted((ROOT / "btsig/modules/codec/src").glob("*.c")))
    sources.extend(sorted((ROOT / "btsig/modules/wire/src").glob("*.c")))
    sources.extend(
        tmp_path / name
        for name in emitted
        if name.endswith(".c")
        and not name.endswith("/packed_contract.c")
        and not name.endswith("/characteristic_dispatch.c")
    )
    executable = tmp_path / "packed-probe"
    command = ["cc", "-std=c11", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-Wshadow", "-Wundef"]
    command.extend(f"-I{directory}" for directory in includes)
    command.extend(str(source) for source in sources)
    command.extend(["-lm", "-o", str(executable)])
    compiled = subprocess.run(command, check=False, capture_output=True, text=True)
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    result = subprocess.run([str(executable)], check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout == "packed generated integration: OK\n"
