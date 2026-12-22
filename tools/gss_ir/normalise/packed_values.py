"""Build packed code, flag and integer members from validated group lines."""

from __future__ import annotations

import re

from tools.gss_ir.sources.gss import GssNamedValue, GssValueTable
from tools.gss_ir.v1 import ScalarField, ValueSet

from .code_values import apply_code_values
from .packed_lines import _group_lines, _sort_group_lines
from .result import Unsupported
from .value_names import _RULE, _bit_bounds, _identifier, _reserved, _smallest_unsigned

_PACKED_RANGE = re.compile(r"(.+?):\s*(\d+)\s+to\s+(\d+)")
_PACKED_PAREN_RANGE = re.compile(r"(.+?)\s*\((\d+)\s+to\s+(\d+)\)\s*$")
_PACKED_BETWEEN_RANGE = re.compile(r"between\s+(\d+)\s+to\s+(\d+)", re.IGNORECASE)


def _packed_range(lines: list[str]) -> tuple[str, int, int] | None:
    """Read an integer domain from the group label or a later range sentence."""
    if not lines:
        return None
    label = lines[0].rstrip(":")
    ranged = _PACKED_RANGE.fullmatch(label) or _PACKED_PAREN_RANGE.fullmatch(label)
    if ranged is not None:
        return ranged[1], int(ranged[2]), int(ranged[3])
    for line in lines[1:]:
        between = _PACKED_BETWEEN_RANGE.search(line)
        if between is not None:
            return label, int(between[1]), int(between[2])
    return None


def _packed_group(field: ScalarField, entry: GssNamedValue, start: int, end: int) -> ScalarField | Unsupported:
    lines = [line for line in entry.description.splitlines() if line.strip()]
    ranged = _packed_range(lines)
    label = lines[0].rstrip(":") if ranged is None else ranged[0]
    name = _identifier(label)
    if isinstance(name, Unsupported):
        return name
    width = end - start + 1
    maximum = (1 << width) - 1
    wire = _smallest_unsigned(width)
    parsed = _group_lines(lines[1:], width, prose_allowed=ranged is not None)
    if isinstance(parsed, Unsupported):
        return Unsupported(rule=parsed.rule, detail=f"{field.name} bit {entry.raw}: {parsed.detail}")
    sorted_lines = _sort_group_lines(parsed, name, start, end)
    if isinstance(sorted_lines, Unsupported):
        return sorted_lines
    entries, bit_entries = sorted_lines
    minimum = 0 if ranged is None else ranged[1]
    upper = maximum if ranged is None else ranged[2]
    if minimum > upper or upper > maximum:
        return Unsupported(rule=_RULE, detail=f"{name} integer range does not fit the bit slice")
    scalar = ScalarField(name=name, wire_type=wire, minimum=minimum, maximum=upper)
    if entries or bit_entries:
        named = apply_code_values(scalar, GssValueTable(name=label, entries=tuple(entries or bit_entries)))
        if isinstance(named, Unsupported):
            return named
        if isinstance(named, tuple):
            return Unsupported(rule=_RULE, detail=f"{name} code table unexpectedly contains bits")
        scalar = named
    elif ranged is None:
        return Unsupported(rule=_RULE, detail=f"{field.name} bit {entry.raw} has no closed code table or integer range")
    return ScalarField(
        name=scalar.name,
        wire_type=scalar.wire_type,
        minimum=scalar.minimum,
        maximum=scalar.maximum,
        description=field.description,
        enumerators=scalar.enumerators,
        value_set=scalar.value_set,
        bit_offset=start,
        bit_width=width,
    )


def _packed_fields(field: ScalarField, table: GssValueTable, width: int) -> tuple[ScalarField, ...] | Unsupported:
    occupied: set[int] = set()
    singles: list[GssNamedValue] = []
    slices: list[ScalarField] = []
    for entry in table.entries:
        bounds = _bit_bounds(entry.raw)
        if bounds is None:
            return Unsupported(rule=_RULE, detail=f"{field.name} bit {entry.raw!r} is not a bit span")
        start, end = bounds
        if start < 0 or end >= width:
            return Unsupported(rule=_RULE, detail=f"{field.name} bit {entry.raw} does not fit or overlaps")
        bits = set(range(start, end + 1))
        if occupied & bits:
            return Unsupported(rule=_RULE, detail=f"{field.name} bit {entry.raw} does not fit or overlaps")
        occupied.update(bits)
        if start == end or _reserved(entry.description):
            singles.append(entry)
        else:
            built = _packed_group(field, entry, start, end)
            if isinstance(built, Unsupported):
                return built
            slices.append(built)
    named = apply_code_values(field, GssValueTable(name=table.name, entries=tuple(singles)))
    if isinstance(named, Unsupported):
        return named
    expanded = named if isinstance(named, tuple) else (named,)
    if expanded[0].value_set is not ValueSet.FLAGS:
        return Unsupported(rule=_RULE, detail=f"{field.name} packed word requires named flag bits")
    return (expanded[0], *sorted((*expanded[1:], *slices), key=lambda item: item.bit_offset))
