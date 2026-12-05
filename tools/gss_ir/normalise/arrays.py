"""Homogeneous integer arrays with element bounds and octet-sized source cells."""

from __future__ import annotations

import re
from dataclasses import replace

from tools.gss_ir.sources import GssField
from tools.gss_ir.v1 import ARRAY_ELEMENTS, WIRE_SIZE_BYTES, ArraySpec, ScalarField, WireType, with_array

from .field_builders import _scalar
from .result import Unsupported
from .utf8 import ATT_MAX_VALUE_OCTETS

_ARRAY = re.compile(r"([us]int\d+)\s*\[(n|Count|\d+\s*[-\u2013]\s*\d+|\d+)\]")
_SPAN = re.compile(r"(\d+)\s*[-\u2013]\s*(\d+)")


def array_field(raw: GssField, units: dict[str, int]) -> ScalarField | Unsupported | None:
    """Resolve a supported array, leaving other source types for the scalar rules."""
    match = _ARRAY.fullmatch(raw.type_text)
    if not match:
        return None
    element, bound = match.groups()
    if element not in {wire.value for wire in ARRAY_ELEMENTS} or raw.size_in_bits:
        return Unsupported(rule="array", detail=f"unsupported element type or bit size: {raw.type_text}")
    width = WIRE_SIZE_BYTES[WireType(element)]
    low, high = 0, ATT_MAX_VALUE_OCTETS // width
    counted = bound == "Count"
    fixed = bound.isdigit()
    if span := _SPAN.fullmatch(bound):
        low, high = map(int, span.groups())
    elif fixed:
        low = high = int(bound)
    size = raw.size.removeprefix("0 or ")
    if fixed:
        if size != str(high * width):
            return Unsupported(rule="array", detail=f"bounds disagree: {raw.type_text}, {raw.size}")
    elif octets := _SPAN.fullmatch(size):
        start, end = map(int, octets.groups())
        if start % width or end % width or (span and (low, high) != (start // width, end // width)):
            return Unsupported(rule="array", detail=f"bounds disagree: {raw.type_text}, {raw.size}")
        low, high = start // width, end // width
    elif bound in ("Count", "n") and size.replace(" ", "") == f"Count*{width}":
        counted = True
    elif counted or size not in ("variable", "Variable", f"n*{width}"):
        return Unsupported(rule="array", detail=f"unsupported size {raw.size!r}")
    if not 0 <= low <= high or not 0 < high <= ATT_MAX_VALUE_OCTETS // width:
        return Unsupported(rule="array", detail=f"invalid count range {low}..{high}")
    field = _scalar(replace(raw, type_text=element, size=str(width)), units)
    if isinstance(field, Unsupported):
        return field
    if field.transform or field.sentinels:
        return Unsupported(rule="array", detail=f"{raw.field}: transformed or sentinel elements")
    return with_array(field, ArraySpec(minimum=low, capacity=high, count_prefixed=counted))
