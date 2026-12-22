"""Unit tests for emitted schema-table choices."""

from __future__ import annotations

from tests.unit.support.test_fakes import make_ir_document
from tools.gss_ir.emission.layout import _layout
from tools.gss_ir.emission.schema_tables import _field_concerns, _table_layout, wire_domain
from tools.gss_ir.v1 import Enumerator, ScalarField, Sentinel, SentinelMeaning, ValueSet, WireType


def test_wire_domain_clamps_uint64_to_the_codec_integer_domain() -> None:
    assert wire_domain(WireType.UINT64) == (0, (1 << 63) - 1)
    assert wire_domain(WireType.UINT8, bit_width=3) == (0, 7)


def test_wire_domain_uint128_has_no_int64_range_row() -> None:
    assert wire_domain(WireType.UINT128) == (0, 0)


def test_descriptor_omits_full_range_but_keeps_semantic_concerns() -> None:
    field = ScalarField(
        name="flags",
        wire_type=WireType.BOOLEAN8,
        minimum=0,
        maximum=255,
        enumerators=(Enumerator(name="enabled", value=1),),
        value_set=ValueSet.FLAGS,
        sentinels=(Sentinel(raw_value=255, meaning=SentinelMeaning.NOT_KNOWN),),
    )
    item = _layout(make_ir_document(fields=(field,)), {field_key(field): "btsig_flags"}, frozenset())
    table = _table_layout(item)

    concerns = dict(_field_concerns(item.members[0], table, 0))

    assert "RANGE" not in concerns
    assert concerns["FLAGS_MASK"] == "0x1"
    assert concerns["SENTINELS"] == "0, 1"


def field_key(field: ScalarField) -> tuple[str, str]:
    return ("org.bluetooth.characteristic.contract_fixture", field.name)
