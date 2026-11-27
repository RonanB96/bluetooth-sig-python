"""Unit tests for the matching normaliser module."""

from __future__ import annotations

import pytest

from tools.gss_ir.normalise.fixed_size import parse_fixed_size
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.v1 import WireType


def test_fixed_size_accepts_the_wire_width() -> None:
    assert parse_fixed_size("2", WireType.SINT16) == 2


def test_fixed_size_accepts_the_system_id_bit_count() -> None:
    assert parse_fixed_size("64", WireType.UINT64) == 8


@pytest.mark.parametrize("size", ["0 or 4", "variable", "1"])
def test_fixed_size_rejects_variable_and_mismatched_widths(size: str) -> None:
    result = parse_fixed_size(size, WireType.UINT16)

    assert isinstance(result, Unsupported)
    assert result.rule == "fixed_size"
