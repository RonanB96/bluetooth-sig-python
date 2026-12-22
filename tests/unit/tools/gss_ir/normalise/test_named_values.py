"""Unit tests for packed named-value parsing."""

from __future__ import annotations

import msgspec
import pytest

from tests.unit.support.test_fakes import make_ir_document, make_packed_value_table
from tools.gss_ir.normalise import Unsupported
from tools.gss_ir.normalise.named_values import apply_named_values
from tools.gss_ir.sources.gss import GssNamedValue, GssValueTable
from tools.gss_ir.v1 import (
    IrContractError,
    ScalarField,
    ValueSet,
    WireType,
    decode_ir,
    encode_ir,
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


def test_mixed_word_has_local_codes_and_source_widths() -> None:
    fields = _fields(make_packed_value_table())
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
    document = make_ir_document(identifier="org.bluetooth.characteristic.packed_contract", fields=fields)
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
    result = _fields(make_packed_value_table(group))
    assert isinstance(result, Unsupported)
    assert result.rule == "named_values"


@pytest.mark.parametrize("raw", ["0-3", "7-8", "1-9999999999"])
def test_source_spans_are_bounded_before_expansion(raw: str) -> None:
    table = make_packed_value_table()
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
    fields = _fields(make_packed_value_table())
    assert not isinstance(fields, Unsupported)
    bad = msgspec.structs.replace(fields[1], bit_offset=offset, bit_width=width, maximum=maximum)
    with pytest.raises(IrContractError):
        encode_ir(
            make_ir_document(
                identifier="org.bluetooth.characteristic.packed_contract",
                fields=(fields[0], bad, fields[2]),
            )
        )


def test_packed_integer_range_on_a_later_or_parenthetical_line() -> None:
    later = _fields(
        make_packed_value_table(
            "Rolling Segment Counter\nThese bits represent an unsigned integer value between 0 to 6 and count segments."
        )
    )
    parenthetical = _fields(make_packed_value_table("Rolling Segment Number (0 to 6)"))

    assert not isinstance(later, Unsupported)
    assert later[1].minimum == 0
    assert later[1].maximum == 6
    assert not isinstance(parenthetical, Unsupported)
    assert parenthetical[1].minimum == 0
    assert parenthetical[1].maximum == 6


def test_packed_group_allows_intro_prose_before_codes() -> None:
    fields = _fields(
        make_packed_value_table(
            "Advertisement Mode\nThese two bits describe the configuration of advertising:\n"
            "0 = Connectable\n1 = Scannable"
        )
    )

    assert not isinstance(fields, Unsupported)
    assert fields[1].value_set is ValueSet.ENUMERATION
    assert [item.value for item in fields[1].enumerators] == [0, 1]


@pytest.mark.parametrize("separator", [":", "="])
def test_integer_group_and_explicit_bit_group_keep_local_domains(separator: str) -> None:
    integer = _fields(make_packed_value_table("Counter: 1 to 6\nThe counter rolls over."))
    bits = _fields(
        make_packed_value_table(f"Faults\nBit 1 {separator} First\nbIt 2{separator} Second\nBIT 3 {separator}Third")
    )
    assert not isinstance(integer, Unsupported)
    assert integer[1].value_set is None
    assert integer[1].minimum == 1
    assert integer[1].maximum == 6
    assert not isinstance(bits, Unsupported)
    assert bits[1].value_set is ValueSet.FLAGS
    assert [item.value for item in bits[1].enumerators] == [1, 2, 4]


@pytest.mark.parametrize("malformed", ["Bit 2 Second", "Bit 2:", "Bit 2 = ", "Bit x: Second"])
def test_malformed_bit_group_entries_are_rejected(malformed: str) -> None:
    result = _fields(make_packed_value_table(f"Faults\nBit 1: First\n{malformed}\nBit 3: Third"))
    assert isinstance(result, Unsupported)
    assert result.rule == "named_values"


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
    result = _fields(make_packed_value_table(group))
    assert isinstance(result, Unsupported)
    assert detail in result.detail


def test_bare_group_codes_read_as_binary_only_when_decimal_cannot_fit() -> None:
    decimal_outside = _fields(make_packed_value_table("Mode\n00 = A\n01 = B\n10 = C\n11 = D"))
    assert isinstance(decimal_outside, Unsupported)
    wide = _fields(make_packed_value_table("Mode\n000 = A\n001 = B\n010 = C\n100 = D"))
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


def test_interval_table_narrows_to_the_only_non_prohibited_span() -> None:
    field = ScalarField(name="state", wire_type=WireType.UINT8, minimum=0, maximum=15)
    table = GssValueTable(
        name="State",
        entries=(
            GssNamedValue(kind="value", raw="0-3", description="All other values are prohibited."),
            GssNamedValue(kind="value", raw="4-7", description="Permitted interval."),
            GssNamedValue(kind="value", raw="8-15", description="All other values are prohibited."),
        ),
    )

    result = apply_named_values(field, table)

    assert isinstance(result, ScalarField)
    assert (result.minimum, result.maximum) == (4, 7)


@pytest.mark.parametrize(
    "entries",
    [
        (GssNamedValue(kind="value", raw="0-3", description="Allowed."),),
        (
            GssNamedValue(kind="value", raw="0-7", description="Allowed."),
            GssNamedValue(kind="value", raw="9-15", description="Allowed."),
        ),
        (GssNamedValue(kind="bit", raw="0-3", description="Allowed."),),
    ],
)
def test_interval_table_leaves_non_partitioning_shapes_unchanged(
    entries: tuple[GssNamedValue, ...],
) -> None:
    field = ScalarField(name="state", wire_type=WireType.UINT8, minimum=0, maximum=15)

    result = apply_named_values(field, GssValueTable(name="State", entries=entries))

    assert result == field or isinstance(result, Unsupported)


def test_all_rfu_flags_table_allows_only_zero() -> None:
    field = ScalarField(name="flags", wire_type=WireType.BOOLEAN16, minimum=0, maximum=65535)
    table = GssValueTable(
        name="Flags",
        entries=(GssNamedValue(kind="bit", raw="0-15", description="RFU"),),
    )

    result = apply_named_values(field, table)

    assert isinstance(result, ScalarField)
    assert (result.minimum, result.maximum) == (0, 0)
    assert result.value_set is None
    assert result.enumerators == ()
    assert result.rfu is True
