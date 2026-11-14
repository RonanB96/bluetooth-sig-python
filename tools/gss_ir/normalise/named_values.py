"""Dispatch ordinary and packed GSS named-value tables."""

from __future__ import annotations

from tools.gss_ir.sources.gss import GssValueTable
from tools.gss_ir.v1 import ScalarField

from .code_values import _apply_codes, _named_value_width, closed_value_table
from .packed_values import _packed_fields
from .result import Unsupported
from .value_names import _RANGE, _reserved

__all__ = ["apply_named_values", "closed_value_table"]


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
        return field
    if table.entries[0].kind == "bit" and any(
        _RANGE.fullmatch(entry.raw) and not _reserved(entry.description) for entry in table.entries
    ):
        return _packed_fields(field, table, width)
    return _apply_codes(field, table, width)
