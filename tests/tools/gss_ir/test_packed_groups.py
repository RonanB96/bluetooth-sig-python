"""Packed-word contract and compiled generated-code integration checks."""

from __future__ import annotations

import subprocess
from pathlib import Path

import msgspec
import pytest

from tools.gss_ir.emit_cpp import emit_characteristics
from tools.gss_ir.normalise import Unsupported, normalise_identifier
from tools.gss_ir.normalise.assemble import _build_fields, _resolve_value_table, _value_tables
from tools.gss_ir.normalise.named_values import apply_named_values
from tools.gss_ir.normalise.wire_type import implicit_raw_domain, parse_wire_type
from tools.gss_ir.sources.gss import GssField, GssNamedValue, GssValueTable, read_characteristic
from tools.gss_ir.v1 import (
    Enumerator,
    IrContractError,
    IrDocument,
    Provenance,
    ScalarField,
    ValueSet,
    WireType,
    decode_ir,
    encode_ir,
)

ROOT = Path(__file__).resolve().parents[3]
PROMOTED = ("body_composition_feature", "cycling_power_feature", "weight_scale_feature")


def test_referenced_table_reused_by_abstract_members() -> None:
    table = GssValueTable(
        name="State",
        entries=(
            GssNamedValue(kind="value", raw="0", description="Idle"),
            GssNamedValue(kind="value", raw="1", description="Active"),
        ),
    )
    description = r"Before \autoref{sec:org.bluetooth.characteristic.example/field/state}. After."
    fields = tuple(
        GssField(field=name, type_text="uint1", size="1", description=description) for name in ("First", "Second")
    )
    result = _build_fields(
        fields,
        {"state": table},
        root=ROOT,
        units={},
        stack=frozenset(),
        identifier="org.bluetooth.characteristic.example",
        defined=frozenset({"state"}),
    )
    assert not isinstance(result, Unsupported)
    assert [field.name for field in result] == ["first", "second"]
    assert all(field.description == description for field in result)
    assert all(field.value_set is ValueSet.ENUMERATION for field in result)
    assert all(
        [(item.name, item.value) for item in field.enumerators] == [("idle", 0), ("active", 1)] for field in result
    )


@pytest.mark.parametrize(
    ("case", "detail"),
    [
        ("cross", None),
        ("prose_only", None),
        ("missing_document", "table target org.bluetooth.characteristic.absent"),
        ("missing_table", "missing value table"),
        ("ambiguous", "ambiguous table references"),
        ("duplicate_table", "duplicate value table"),
    ],
)
def test_explicit_table_resolution_contract(tmp_path: Path, case: str, detail: str | None) -> None:
    directory = tmp_path / "bluetooth_sig/gss"
    directory.mkdir(parents=True)
    target = "org.bluetooth.characteristic.target"
    path = directory / f"{target}.yaml"
    path.write_text(
        "characteristic:\n  identifier: " + target + "\n  name: Target\n  description: Target documentation\n"
        "  structure:\n    - field: Shared State\n      type: uint8\n      size: '1'\n"
        "  fields:\n    - name: Shared State\n      values:\n"
        "        - value: '0'\n          description: Idle\n"
        "        - value: '1'\n          description: Active\n"
        "    - name: Prose Only\n      description: Described without values.\n"
        + (
            "    - name: Shared-State\n      values:\n        - value: '0'\n          description: Idle\n"
            if case == "duplicate_table"
            else ""
        ),
        encoding="utf-8",
    )
    slug = {"missing_table": "absent", "prose_only": "prose_only"}.get(case, "shared_state")
    referenced = "org.bluetooth.characteristic.absent" if case == "missing_document" else target
    description = rf"Before \autoref{{sec:{referenced}/field/{slug}}}. After."
    if case == "ambiguous":
        description += rf" \autoref{{sec:{target}/field/other}}"
    raw = GssField(field="Member", type_text="uint1", size="1", description=description)
    result = _resolve_value_table(
        raw, {}, frozenset(), identifier="org.bluetooth.characteristic.example", root=tmp_path
    )
    if case == "cross":
        assert isinstance(result, GssValueTable)
        assert result.name == "Shared State"
        assert [entry.raw for entry in result.entries] == ["0", "1"]
    elif case == "prose_only":
        assert result is None
    else:
        assert isinstance(result, Unsupported)
        assert result.rule == "named_values"
        assert detail is not None
        assert detail in result.detail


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


def test_mixed_word_has_local_codes_and_source_widths() -> None:
    fields = _fields(_table())
    assert not isinstance(fields, Unsupported)
    assert all(field.description == "Packed word field documentation." for field in fields)
    assert [(field.name, field.bit_offset, field.bit_width) for field in fields] == [
        ("word", 0, 0),
        ("mode", 1, 3),
        ("word_reserved", 4, 4),
    ]
    assert fields[0].value_set is ValueSet.FLAGS
    assert fields[1].wire_type is WireType.UINT8
    assert fields[1].value_set is ValueSet.ENUMERATION
    assert [(code.name, code.value) for code in fields[1].enumerators] == [
        ("idle", 0),
        ("active", 2),
        ("complete", 5),
    ]
    document = _document("packed_contract", 1, fields)
    assert decode_ir(encode_ir(document), require_canonical=True) == document


@pytest.mark.parametrize(
    "group",
    [
        "Mode\n0 = Idle\n8 = Outside",
        "Mode\n0 = Idle\n0 = Duplicate",
        "Mode\n0 = Idle\n0-2 = RFU",
        "Mode\n0 = Idle\n7-8 = RFU",
        "Mode\n0 = Idle\nunknown = RFU",
        "Mode\n0 = Idle\nunmapped prose",
        "Mode: 0 to 8",
        "Mode: 7 to 2",
        "Mode\n10 = Outside\n11 = Outside too",
    ],
)
def test_malformed_group_mapping_is_rejected(group: str) -> None:
    result = _fields(_table(group))
    assert isinstance(result, Unsupported)
    assert result.rule == "named_values"


@pytest.mark.parametrize("raw", ["0-3", "7-8", "1-9999999999"])
def test_source_spans_are_bounded_before_expansion(raw: str) -> None:
    table = _table()
    result = _fields(
        GssValueTable(
            name=table.name,
            entries=(
                table.entries[0],
                GssNamedValue(kind="bit", raw=raw, description=table.entries[1].description),
                table.entries[2],
            ),
        )
    )
    assert isinstance(result, Unsupported)
    assert result.rule == "named_values"


@pytest.mark.parametrize(("offset", "width", "maximum"), [(0, 3, 7), (6, 3, 7), (1, 3, 8), (1, 9, 7)])
def test_ir_rejects_overlap_extent_and_domain(offset: int, width: int, maximum: int) -> None:
    fields = _fields(_table())
    assert not isinstance(fields, Unsupported)
    bad = msgspec.structs.replace(fields[1], bit_offset=offset, bit_width=width, maximum=maximum)
    with pytest.raises(IrContractError):
        encode_ir(_document("packed_contract", 1, (fields[0], bad, fields[2])))


@pytest.mark.parametrize("separator", [":", "="])
def test_integer_group_and_explicit_bit_group_keep_local_domains(separator: str) -> None:
    integer = _fields(_table("Counter: 1 to 6\nThe counter rolls over."))
    bits = _fields(_table(f"Faults\nBit 1 {separator} First\nbIt 2{separator} Second\nBIT 3 {separator}Third"))
    assert not isinstance(integer, Unsupported)
    assert integer[1].value_set is None
    assert integer[1].minimum == 1
    assert integer[1].maximum == 6
    assert not isinstance(bits, Unsupported)
    assert bits[1].value_set is ValueSet.FLAGS
    assert [item.value for item in bits[1].enumerators] == [1, 2, 4]


@pytest.mark.parametrize("malformed", ["Bit 2 Second", "Bit 2:", "Bit 2 = ", "Bit x: Second"])
def test_malformed_bit_group_entries_are_rejected(malformed: str) -> None:
    result = _fields(_table(f"Faults\nBit 1: First\n{malformed}\nBit 3: Third"))
    assert isinstance(result, Unsupported)
    assert result.rule == "named_values"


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
    ("group", "detail"),
    [
        ("Mode\n0 = Idle\n1 = Active\n2 = RFU\nstray prose", "unrecognised group line"),
        ("Mode\n0 = Idle\nBit 2: Mixed", "mix codes and bits"),
        ("Mode\nBit 0: Below the slice", "outside bits"),
        ("Mode\nBit 9: Above the slice", "outside bits"),
        ("Mode\n0 = Idle\n9 = Too large", "does not fit"),
        ("Mode\n0 = Idle\n3-2 = RFU", "reversed"),
    ],
)
def test_group_recognisers_reject_what_they_do_not_claim(group: str, detail: str) -> None:
    result = _fields(_table(group))
    assert isinstance(result, Unsupported)
    assert detail in result.detail


def test_bare_group_codes_read_as_binary_only_when_decimal_cannot_fit() -> None:
    decimal_outside = _fields(_table("Mode\n00 = A\n01 = B\n10 = C\n11 = D"))
    assert isinstance(decimal_outside, Unsupported)
    wide = _fields(_table("Mode\n000 = A\n001 = B\n010 = C\n100 = D"))
    assert not isinstance(wide, Unsupported)
    assert [item.value for item in wide[1].enumerators] == [0, 1, 2, 4]


def test_bare_group_code_ambiguous_between_decimal_and_binary_is_rejected() -> None:
    # Width 5: "00010" is decimal 10 or binary 2, and both fit the slice.
    table = GssValueTable(
        name="Word",
        entries=(GssNamedValue(kind="bit", raw="0-4", description="Mode\n00010 = A\n00011 = B"),),
    )
    result = apply_named_values(ScalarField(name="word", wire_type=WireType.BOOLEAN8, minimum=0, maximum=255), table)
    assert isinstance(result, Unsupported)
    assert "ambiguous" in result.detail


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
    for name in (*PROMOTED, "glucose_feature", "contact_status_8", "pushbutton_status_8"):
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
    for document in (abstract, wide):
        (ir / f"{document.identifier}.json").write_bytes(encode_ir(document))
    emitted = emit_characteristics(ROOT / "tools/gss_ir/characteristics.json", root=ROOT, output_root=tmp_path)
    includes = [ROOT / f"btsig/modules/{module}/include" for module in ("codec", "schema", "types", "wire")]
    includes.extend([ROOT / "btsig/modules/wire/src", tmp_path / "btsig/generated/packed_contract/src"])
    includes.extend(sorted((tmp_path / "btsig/generated").glob("*/include")))
    sources = [ROOT / "tests/tools/gss_ir/packed_groups_probe.c"]
    sources.extend(sorted((ROOT / "btsig/modules/codec/src").glob("*.c")))
    sources.extend(sorted((ROOT / "btsig/modules/wire/src").glob("*.c")))
    sources.extend(
        tmp_path / name for name in emitted if name.endswith(".c") and not name.endswith("/packed_contract.c")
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
