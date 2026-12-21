"""Unit tests for the matching normaliser module."""

from __future__ import annotations

from tools.gss_ir.normalise.prohibited import OutsideRange, parse_prohibited
from tools.gss_ir.normalise.result import Unsupported


def test_prohibited_and_reserved_add_no_ir_kind() -> None:
    prohibited = parse_prohibited("All other values are prohibited.")
    reserved = parse_prohibited("All other values are reserved for future use.")

    assert isinstance(prohibited, OutsideRange)
    assert isinstance(reserved, OutsideRange)


def test_prohibited_rejects_a_hole_inside_the_range() -> None:
    result = parse_prohibited("0x01 is prohibited")

    assert isinstance(result, Unsupported)
    assert result.rule == "prohibited"


def test_prohibited_accepts_a_reserved_slot_and_a_hamming_remainder() -> None:
    assert parse_prohibited("Reserved for Future Use (RFU)") is None
    assert parse_prohibited("Reserved bits shall be set to zero.") is None
    assert parse_prohibited("Reserved for Future Use (RFU) bits in the Flags fields shall be set to 0.") is None
    assert (
        parse_prohibited(
            "Constant. This byte is reserved for OEM use. Returning zero is recommended when the field is not used."
        )
        is None
    )
    hamming = parse_prohibited(
        "All not already defined Hamming code values within 0x00 and 0xFF are reserved for future use.\n"
        "All other values are prohibited."
    )

    assert isinstance(hamming, OutsideRange)
