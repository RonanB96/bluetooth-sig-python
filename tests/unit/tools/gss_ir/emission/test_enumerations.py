"""Unit tests for C enumeration rendering."""

from tests.unit.support.test_fakes import make_ir_document
from tools.gss_ir.emission.enumerations import _c_enumerations, _enumerator_expr, _shared_enum_members
from tools.gss_ir.emission.layout import _layout
from tools.gss_ir.v1 import Enumerator, ScalarField, ValueSet, WireType


def test_flag_expression_avoids_narrow_shift_for_bit_32() -> None:
    field = ScalarField(
        name="flags",
        wire_type=WireType.UINT64,
        minimum=0,
        maximum=(1 << 40) - 1,
        enumerators=(Enumerator(name="wide", value=1 << 32),),
        value_set=ValueSet.FLAGS,
    )
    item = _layout(
        make_ir_document(fields=(field,)),
        {("org.bluetooth.characteristic.contract_fixture", "flags"): "btsig_flags"},
        frozenset(),
    )
    member = item.members[0]

    assert _enumerator_expr(member, field.enumerators[0]) == "1ULL << 32"
    rendered = _c_enumerations((member,), include_shared=False)
    assert "static const btsig_flags BTSIG_FLAGS_WIDE = 1ULL << 32;" in rendered


def test_shared_enum_members_are_deduplicated_by_c_type() -> None:
    field = ScalarField(
        name="state",
        wire_type=WireType.UINT8,
        minimum=0,
        maximum=255,
        enumerators=(Enumerator(name="one", value=1),),
        value_set=ValueSet.ENUMERATION,
    )
    documents = tuple(
        make_ir_document(identifier=f"org.bluetooth.characteristic.{suffix}", uuid=index, fields=(field,))
        for index, suffix in enumerate(("one", "two"), start=1)
    )
    names = {(document.identifier, "state"): "btsig_shared_state" for document in documents}
    layouts = tuple(_layout(document, names, frozenset({"btsig_shared_state"})) for document in documents)

    assert [member.c_enum_type for member in _shared_enum_members(layouts)] == ["btsig_shared_state"]
