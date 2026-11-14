"""Flag-gated optional fields: grammar, IR contract and the compiled codec."""

from __future__ import annotations

import subprocess
from pathlib import Path

import msgspec
import pytest

from tools.gss_ir.emit_cpp import emit_characteristics
from tools.gss_ir.normalise import Unsupported, normalise_identifier
from tools.gss_ir.normalise.assemble import _build_fields
from tools.gss_ir.sources.gss import GssField
from tools.gss_ir.v1 import (
    Enumerator,
    IrContractError,
    IrDocument,
    Presence,
    Provenance,
    ScalarField,
    ValueSet,
    WireType,
    encode_ir,
)

ROOT = Path(__file__).resolve().parents[3]
IDENTIFIER = "org.bluetooth.characteristic.presence_contract"


def _flags() -> GssField:
    return GssField(field="Flags", type_text="uint8", size="1", description="Abstract flags.")


def _gated(name: str, size: str, condition: str, type_text: str = "uint16") -> GssField:
    return GssField(field=name, type_text=type_text, size=size, description=condition)


def _build(*fields: GssField) -> tuple[ScalarField, ...] | Unsupported:
    return _build_fields(
        fields,
        {},
        root=ROOT,
        units={},
        stack=frozenset(),
        identifier="org.bluetooth.characteristic.example",
        defined=frozenset(),
    )


@pytest.mark.parametrize(
    ("condition", "expected"),
    [
        ("Present if bit 3 of Flags field is set to 1", Presence(bit=3, when_set=True)),
        ("Present if bit 0 of the Flags field is set to 0", Presence(bit=0, when_set=False)),
        ("Abstract description.\nPresent if bit 2 of Flags field is set to 1", Presence(bit=2, when_set=True)),
    ],
)
def test_recognised_condition_gates_the_field(condition: str, expected: Presence) -> None:
    built = _build(_flags(), _gated("Extra", "0 or 2", condition))

    assert not isinstance(built, Unsupported)
    assert built[1].presence == expected
    assert built[0].presence is None


@pytest.mark.parametrize(
    "condition",
    [
        "Present if bits 3 and 4 of Flags field are set to 1",
        "Present if value of Selector field is 4",
        "Present if bit 1 of Other field is set to 1",
        "Present if bit 1 of Flags field is set to 1 and bit 2 of Flags field is set to 1",
        "Always present unless bit 1 of Flags field is set to 1. Present if bit 1 of Flags field is set to 0",
    ],
)
def test_other_present_if_forms_are_rejected(condition: str) -> None:
    built = _build(_flags(), _gated("Extra", "0 or 2", condition))

    assert isinstance(built, Unsupported)
    assert built.rule == "presence"


def test_optional_size_needs_a_condition_and_a_condition_needs_optional_size() -> None:
    without_condition = _build(_flags(), _gated("Extra", "0 or 2", "No condition"))
    plain_size = _build(_flags(), _gated("Extra", "2", "Present if bit 1 of Flags field is set to 1"))

    assert isinstance(without_condition, Unsupported)
    assert isinstance(plain_size, Unsupported)
    assert plain_size.rule == "presence"


def test_leading_field_cannot_be_optional() -> None:
    built = _build(_gated("Flags", "0 or 1", "Present if bit 0 of Flags field is set to 1", "uint8"))

    assert isinstance(built, Unsupported)
    assert built.rule == "presence"


def test_complementary_gates_pair_into_one_name() -> None:
    narrow = _gated("Value (8 bit)", "0 or 1", "Present if bit 0 of Flags field is set to 0", "uint8")
    wide = _gated("Value (16 bit)", "0 or 2", "Present if bit 0 of Flags field is set to 1")

    built = _build(_flags(), narrow, wide)

    assert not isinstance(built, Unsupported)
    assert [field.name for field in built] == ["flags", "value", "value"]
    assert [field.wire_type for field in built[1:]] == [WireType.UINT8, WireType.UINT16]


@pytest.mark.parametrize(
    ("second_condition", "second_type"),
    [
        ("Present if bit 0 of Flags field is set to 0", "uint16"),
        ("Present if bit 1 of Flags field is set to 1", "uint16"),
        ("Present if bit 0 of Flags field is set to 1", "sint16"),
    ],
)
def test_repeated_name_needs_complementary_gates_and_one_member_type(second_condition: str, second_type: str) -> None:
    first = _gated("Value (a)", "0 or 1", "Present if bit 0 of Flags field is set to 0", "uint8")
    second = _gated("Value (b)", "0 or 2", second_condition, second_type)

    assert isinstance(_build(_flags(), first, second), Unsupported)


def test_repeated_name_without_gates_is_a_duplicate() -> None:
    plain = GssField(field="Value", type_text="uint8", size="1", description="")

    built = _build(_flags(), plain, plain)

    assert isinstance(built, Unsupported)
    assert built.rule == "field_name"


def _document(fields: tuple[ScalarField, ...]) -> IrDocument:
    return IrDocument(
        schema_version=1,
        identifier=IDENTIFIER,
        uuid=3,
        provenance=Provenance(source_path="abstract presence contract", source_identifier=IDENTIFIER),
        fields=fields,
    )


def _flags_field() -> tuple[ScalarField, ScalarField]:
    return (
        ScalarField(
            name="flags",
            wire_type=WireType.BOOLEAN8,
            minimum=0,
            maximum=255,
            enumerators=(
                Enumerator(name="wide", value=1),
                Enumerator(name="has_extra", value=2),
                Enumerator(name="no_tail", value=4),
            ),
            value_set=ValueSet.FLAGS,
        ),
        ScalarField(name="flags_reserved", wire_type=WireType.UINT8, minimum=0, maximum=31, bit_offset=3, bit_width=5),
    )


def _contract_fields() -> tuple[ScalarField, ...]:
    return (
        *_flags_field(),
        ScalarField(
            name="value",
            wire_type=WireType.UINT8,
            minimum=0,
            maximum=250,
            presence=Presence(bit=0, when_set=False),
        ),
        ScalarField(
            name="value",
            wire_type=WireType.UINT16,
            minimum=0,
            maximum=60000,
            presence=Presence(bit=0, when_set=True),
        ),
        ScalarField(
            name="extra",
            wire_type=WireType.UINT16,
            minimum=0,
            maximum=65535,
            presence=Presence(bit=1, when_set=True),
        ),
        ScalarField(
            name="tail",
            wire_type=WireType.UINT8,
            minimum=0,
            maximum=255,
            presence=Presence(bit=2, when_set=False),
        ),
    )


def _with(fields: tuple[ScalarField, ...], index: int, **changes: object) -> tuple[ScalarField, ...]:
    return (*fields[:index], msgspec.structs.replace(fields[index], **changes), *fields[index + 1 :])


@pytest.mark.parametrize(
    "mutate",
    [
        lambda fields: _with(fields, 0, presence=Presence(bit=0, when_set=True)),
        lambda fields: _with(fields, 4, presence=Presence(bit=8, when_set=True)),
        lambda fields: _with(fields, 4, wire_type=WireType.UTF8, minimum=0, maximum=0),
        lambda fields: _with(fields, 3, presence=Presence(bit=0, when_set=False)),
        lambda fields: (*fields, fields[3]),
    ],
)
def test_ir_rejects_a_malformed_gate_or_variant(mutate: object) -> None:
    with pytest.raises(IrContractError):
        encode_ir(_document(mutate(_contract_fields())))  # type: ignore[operator]


def test_compiled_optional_fields_round_trip(tmp_path: Path) -> None:
    ir = tmp_path / "generated/ir/1"
    ir.mkdir(parents=True)
    rsc = normalise_identifier("org.bluetooth.characteristic.rsc_measurement")
    assert not isinstance(rsc, Unsupported)
    contract = _document(_contract_fields())
    for document in (rsc, contract):
        (ir / f"{document.identifier}.json").write_bytes(encode_ir(document))
    emitted = emit_characteristics(ROOT / "tools/gss_ir/characteristics.json", root=ROOT, output_root=tmp_path)
    includes = [ROOT / f"btsig/modules/{module}/include" for module in ("codec", "schema", "types", "wire")]
    includes.append(ROOT / "btsig/modules/wire/src")
    includes.extend(sorted((tmp_path / "btsig/generated").glob("*/include")))
    sources = [ROOT / "tests/tools/gss_ir/presence_probe.c"]
    sources.extend(sorted((ROOT / "btsig/modules/codec/src").glob("*.c")))
    sources.extend(sorted((ROOT / "btsig/modules/wire/src").glob("*.c")))
    sources.extend(tmp_path / name for name in emitted if name.endswith(".c"))
    executable = tmp_path / "presence-probe"
    command = ["cc", "-std=c11", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-Wshadow", "-Wundef"]
    command.extend(f"-I{directory}" for directory in includes)
    command.extend(str(source) for source in sources)
    command.extend(["-lm", "-o", str(executable)])
    compiled = subprocess.run(command, check=False, capture_output=True, text=True)
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    result = subprocess.run([str(executable)], check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout == "presence: OK\n"
