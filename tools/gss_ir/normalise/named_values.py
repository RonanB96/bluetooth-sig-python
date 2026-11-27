"""Dispatch ordinary and packed GSS named-value tables."""

from __future__ import annotations

from tools.gss_ir.sources.gss import GssValueTable
from tools.gss_ir.v1 import ScalarField, with_range

from .code_values import _apply_codes, _named_value_width, closed_value_table
from .packed_values import _packed_fields
from .result import Unsupported
from .value_names import _RANGE, _bit_bounds, _reserved

__all__ = ["apply_named_values", "closed_value_table"]


def _interval_field(field: ScalarField, table: GssValueTable) -> ScalarField:
    """Use one allowed interval only when the spans partition the raw domain (CTES Table 3.3)."""
    spans: list[tuple[int, int, bool]] = []
    for entry in table.entries:
        if entry.kind != "value" or not _RANGE.fullmatch(entry.raw):
            return field
        bounds = _bit_bounds(entry.raw)
        if bounds is None:
            return field
        spans.append((*bounds, entry.description.strip().casefold() == "all other values are prohibited."))
    next_value = field.minimum
    allowed = []
    for low, high, prohibited in sorted(spans):
        if low != next_value:
            return field
        next_value = high + 1
        if not prohibited:
            allowed.append((low, high))
    if next_value == field.maximum + 1 and len(allowed) == 1:
        low, high = allowed[0]
        return with_range(field, low, high)
    return field


def apply_named_values(field: ScalarField, table: GssValueTable) -> ScalarField | tuple[ScalarField, ...] | Unsupported:
    """Attach ordinary codes and flags or expand packed bit spans into members.

    Args:
        field: Field already parsed from the structure entry.
        table: Raw codes or bits for that field.

    Returns:
        One named field, a tuple including slice members, or an unsupported result.
    """
    width = _named_value_width(field, table)
    if isinstance(width, Unsupported):
        return width
    if width is None:
        return _interval_field(field, table)
    if table.entries[0].kind == "bit" and any(
        _RANGE.fullmatch(entry.raw) and not _reserved(entry.description) for entry in table.entries
    ):
        return _packed_fields(field, table, width)
    return _apply_codes(field, table, width)
