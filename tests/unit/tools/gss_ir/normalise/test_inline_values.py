"""Unit tests for inline colon enumerations."""

from __future__ import annotations

from tools.gss_ir.normalise.inline_values import inline_table_for_wire, parse_inline_values
from tools.gss_ir.v1 import WireType


def test_day_of_week_inline_list_is_a_closed_table() -> None:
    table = parse_inline_values(
        "Day of Week",
        "0: Unknown\n1: Monday\n2: Tuesday\n7: Sunday\n8\u2013255: Reserved for Future Use",
    )

    assert table is not None
    assert [entry.raw for entry in table.entries] == ["0", "1", "2", "7", "8\u2013255"]


def test_dst_offset_accepts_an_all_other_remainder() -> None:
    table = parse_inline_values(
        "DST Offset",
        "0: Standard Time\n2: Half an hour Daylight Time (+ 0.5h)\n255: DST offset unknown\n"
        "All other values: Reserved for Future Use",
    )

    assert table is not None
    assert table.entries[-1].description == "Reserved for Future Use"


def test_prose_description_is_not_an_inline_table() -> None:
    assert parse_inline_values("Temperature", "Represented values: M = 1, d = -2, b = 0") is None
    assert parse_inline_values("Flags", "See the Flags table.") is None


def test_intro_prose_before_colon_codes_is_kept() -> None:
    table = parse_inline_values(
        "Adjust Reason",
        "This field represents reason(s) for adjusting time.\n"
        "0: Manual Time Update\n"
        "1: External Reference Time Update\n"
        "4\u20137: Reserved for Future Use",
    )

    assert table is not None
    assert [entry.raw for entry in table.entries] == ["0", "1", "4\u20137"]


def test_trailing_prose_after_colon_codes_is_rejected() -> None:
    assert (
        parse_inline_values(
            "Adjust Reason",
            "0: Manual Time Update\n1: External Reference Time Update\nSee the service text.",
        )
        is None
    )


def test_boolean_inline_codes_become_flag_bits() -> None:
    table = parse_inline_values(
        "Adjust Reason",
        "0: Manual Time Update\n1: External Reference Time Update\n4\u20137: Reserved for Future Use",
    )

    assert table is not None
    flagged = inline_table_for_wire(table, WireType.BOOLEAN8)
    enumerated = inline_table_for_wire(table, WireType.UINT8)

    assert [entry.kind for entry in flagged.entries] == ["bit", "bit", "bit"]
    assert [entry.kind for entry in enumerated.entries] == ["value", "value", "value"]
