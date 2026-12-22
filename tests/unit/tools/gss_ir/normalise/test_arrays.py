"""Unit tests for supported homogeneous array contracts."""

from __future__ import annotations

import pytest

from tools.gss_ir.normalise.arrays import array_field
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.sources.gss import GssField
from tools.gss_ir.v1 import WireType


@pytest.mark.parametrize(
    ("bound", "size", "minimum", "capacity", "count_prefixed"),
    [
        ("Count", "Count * 2", 0, 256, True),
        ("n", "variable", 0, 256, False),
        ("1-3", "2-6", 1, 3, False),
        ("0-9", "0-18", 0, 9, False),
        ("2", "4", 2, 2, False),
        ("2", "0 or 4", 2, 2, False),
    ],
)
def test_array_resolves_octet_bounds(
    bound: str,
    size: str,
    minimum: int,
    capacity: int,
    count_prefixed: bool,
) -> None:
    result = array_field(GssField(field="Values", type_text=f"uint16[{bound}]", size=size, description=""), {})

    assert not isinstance(result, Unsupported)
    assert result is not None
    assert result.array is not None
    assert (result.array.minimum, result.array.capacity, result.array.count_prefixed) == (
        minimum,
        capacity,
        count_prefixed,
    )
    assert result.minimum == 0
    assert result.maximum == 0xFFFF


@pytest.mark.parametrize(
    ("field", "detail"),
    [
        (
            GssField(field="Values", type_text="uint7[0-4]", size="0-4", description=""),
            "unsupported element type or bit size",
        ),
        (
            GssField(field="Values", type_text="uint24[0-2]", size="0-6", description=""),
            "unsupported element type or bit size",
        ),
        (
            GssField(field="Values", type_text="uint16[1-3]", size="4-6", description=""),
            "bounds disagree",
        ),
        (
            GssField(field="Values", type_text="uint16[Count]", size="variable", description=""),
            "unsupported size",
        ),
        (
            GssField(field="Values", type_text="uint16[300-200]", size="600-400", description=""),
            "invalid count range",
        ),
    ],
)
def test_array_rejects_unrepresentable_source_shapes(field: GssField, detail: str) -> None:
    result = array_field(field, {})

    assert isinstance(result, Unsupported)
    assert result.rule == "array"
    assert detail in result.detail


def test_uint48_array_keeps_six_octet_elements() -> None:
    result = array_field(
        GssField(
            field="Addresses",
            type_text="uint48[]",
            size="6-252",
            description="Allowed range is 0 to 281474976710655.",
        ),
        {},
    )

    assert not isinstance(result, Unsupported)
    assert result is not None
    assert result.wire_type is WireType.UINT48
    assert result.array is not None
    assert (result.array.minimum, result.array.capacity) == (1, 42)


@pytest.mark.parametrize(
    "description",
    [
        "M = 2, d = 0, b = 0",
        'A value of 0xFFFF represents "value is not known".',
    ],
)
def test_array_rejects_transform_and_sentinel_elements(description: str) -> None:
    raw = GssField(
        field="Values",
        type_text="uint16[n]",
        size="n*2",
        description=description,
    )

    result = array_field(raw, {})

    assert isinstance(result, Unsupported)
    assert result.rule == "array"
