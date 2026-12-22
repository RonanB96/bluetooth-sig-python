"""Unit tests for typed C member layout."""

from __future__ import annotations

import pytest

from tests.unit.support.test_fakes import make_ir_document
from tools.gss_ir.emission.layout import _enum_storage, _layout
from tools.gss_ir.emission.model import EmitError
from tools.gss_ir.v1 import ArraySpec, Enumerator, Presence, ScalarField, Transform, ValueSet, WireType


def test_layout_aligns_scalars_and_variants_share_one_member() -> None:
    document = make_ir_document(
        identifier="org.bluetooth.characteristic.contract_fixture",
        fields=(
            ScalarField(name="prefix", wire_type=WireType.UINT8, minimum=0, maximum=255),
            ScalarField(
                name="value",
                wire_type=WireType.UINT8,
                minimum=0,
                maximum=255,
                presence=Presence(bit=0, when_set=False),
            ),
            ScalarField(
                name="value",
                wire_type=WireType.UINT32,
                minimum=0,
                maximum=0xFFFFFFFF,
                presence=Presence(bit=0, when_set=True),
            ),
        ),
    )

    layout = _layout(document, {}, frozenset())

    assert [(member.name, member.offset, member.size) for member in layout.members] == [
        ("prefix", 0, 1),
        ("value", 4, 4),
        ("value", 4, 4),
    ]
    assert layout.size == 8
    assert layout.members[2].shares_member


def test_layout_expands_arrays_and_scaled_values() -> None:
    document = make_ir_document(
        fields=(
            ScalarField(
                name="codes",
                wire_type=WireType.UINT16,
                minimum=0,
                maximum=0xFFFF,
                array=ArraySpec(minimum=1, capacity=3, count_prefixed=False),
            ),
            ScalarField(
                name="scaled",
                wire_type=WireType.SINT16,
                minimum=-10,
                maximum=10,
                transform=Transform(coefficient=1, decimal_exponent=-2),
            ),
        )
    )

    layout = _layout(document, {}, frozenset())

    assert (layout.members[0].offset, layout.members[0].size) == (0, 8)
    assert layout.members[1].c_type == "double"
    assert layout.members[1].offset == 8
    assert layout.size == 16


def test_enum_storage_rejects_negative_wide_flags() -> None:
    field = ScalarField(
        name="flags",
        wire_type=WireType.UINT64,
        minimum=0,
        maximum=(1 << 63) - 1,
        enumerators=(Enumerator(name="negative", value=-1),),
        value_set=ValueSet.FLAGS,
    )

    with pytest.raises(EmitError, match="signed enumerators"):
        _enum_storage(field)


def test_enum_member_uses_fixed_width_storage() -> None:
    field = ScalarField(
        name="location",
        wire_type=WireType.UINT8,
        minimum=0,
        maximum=6,
        enumerators=(Enumerator(name="chest", value=1),),
        value_set=ValueSet.ENUMERATION,
    )
    layout = _layout(
        make_ir_document(fields=(field,)),
        {("org.bluetooth.characteristic.contract_fixture", "location"): "btsig_location"},
        frozenset(),
    )

    assert layout.members[0].c_type == "int32_t"
    assert layout.members[0].size == 4
    assert layout.members[0].value_kind == "BTSIG_VALUE_SINT32"


def test_flags_member_uses_uint32_storage() -> None:
    field = ScalarField(
        name="flags",
        wire_type=WireType.UINT8,
        minimum=0,
        maximum=3,
        enumerators=(Enumerator(name="enabled", value=1),),
        value_set=ValueSet.FLAGS,
    )
    layout = _layout(
        make_ir_document(fields=(field,)),
        {("org.bluetooth.characteristic.contract_fixture", "flags"): "btsig_flags"},
        frozenset(),
    )

    assert layout.members[0].c_type == "uint32_t"
    assert layout.members[0].size == 4
    assert layout.members[0].value_kind == "BTSIG_VALUE_UINT32"


def test_enum_storage_selects_uint64_for_wide_flag_masks() -> None:
    field = ScalarField(
        name="flags",
        wire_type=WireType.UINT64,
        minimum=0,
        maximum=(1 << 63) - 1,
        enumerators=(Enumerator(name="wide", value=1 << 40),),
        value_set=ValueSet.FLAGS,
    )

    assert _enum_storage(field) == ("uint64_t", 8, 8, "BTSIG_VALUE_UINT64")
