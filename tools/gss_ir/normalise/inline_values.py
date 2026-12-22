"""Read a colon-separated enumeration written on a structure description."""

from __future__ import annotations

import re
from dataclasses import replace

from tools.gss_ir.sources.gss import GssNamedValue, GssValueTable
from tools.gss_ir.v1 import WireType

from .result import Unsupported
from .value_names import _RANGE, _reserved

_CODE = re.compile(r"^(?P<raw>0x[0-9A-Fa-f]+|\d+)\s*:\s*(?P<label>\S.*)$")
_SPAN = re.compile(
    r"^(?P<raw>(?:0x[0-9A-Fa-f]+|\d+)\s*[\u2013\u2014-]\s*(?:0x[0-9A-Fa-f]+|\d+))\s*:\s*(?P<label>\S.*)$"
)
_OTHER = re.compile(r"^All other values:\s*(?P<label>\S.*)$", re.IGNORECASE)
_BOOLEAN_WIRE = frozenset({WireType.BOOLEAN8, WireType.BOOLEAN16, WireType.BOOLEAN24, WireType.BOOLEAN32})
_MINIMUM_INLINE_ENTRIES = 2


def _recognised_entry(line: str) -> GssNamedValue | None:
    other = _OTHER.fullmatch(line)
    if other is not None:
        if not _reserved(other.group("label")):
            return None
        return GssNamedValue(kind="value", raw="", description=other.group("label").strip())
    span = _SPAN.fullmatch(line)
    if span is not None:
        if not _reserved(span.group("label")):
            return None
        return GssNamedValue(kind="value", raw=span.group("raw").strip(), description=span.group("label").strip())
    code = _CODE.fullmatch(line)
    if code is None:
        return None
    return GssNamedValue(kind="value", raw=code.group("raw"), description=code.group("label").strip())


def parse_inline_values(name: str, description: str) -> GssValueTable | None:
    """Return an inline code table when the description is a closed named list.

    Intro prose may precede the first code. A later unrecognised line rejects the table.

    Args:
        name: Structure field name used as the table name.
        description: Raw field description.

    Returns:
        A value table, or ``None`` when the description is not a closed inline list.
        A reserved remainder may sit beside the named codes.
    """
    entries: list[GssNamedValue] = []
    saw_code = False
    for raw_line in description.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        entry = _recognised_entry(line)
        if entry is None:
            if saw_code:
                return None
            continue
        if entry.raw and not _RANGE.fullmatch(entry.raw):
            saw_code = True
        entries.append(entry)
    if not saw_code or len(entries) < _MINIMUM_INLINE_ENTRIES:
        return None
    if not any(entry.raw and not _RANGE.fullmatch(entry.raw) for entry in entries):
        return None
    return GssValueTable(name=name, entries=tuple(entries))


def inline_table_for_wire(table: GssValueTable, wire: WireType | Unsupported) -> GssValueTable:
    """Treat colon codes on a Boolean wire as flag bits.

    Args:
        table: Inline table parsed from the field description.
        wire: Parsed wire type, or an unsupported result.

    Returns:
        The same table, or a copy whose entries use ``bit`` kinds.
    """
    if not isinstance(wire, WireType) or wire not in _BOOLEAN_WIRE:
        return table
    return GssValueTable(
        name=table.name,
        entries=tuple(replace(entry, kind="bit") for entry in table.entries),
    )
