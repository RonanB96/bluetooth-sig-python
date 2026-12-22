"""Attach ordinary enumeration, flag and reserved-run fields."""

from __future__ import annotations

from itertools import pairwise

from tools.gss_ir.sources.gss import GssNamedValue, GssValueTable
from tools.gss_ir.v1 import SUBBYTE_WIDTHS, Enumerator, ScalarField, ValueSet, WireType, with_range, with_rfu

from .result import Unsupported
from .value_names import _RULE, _bit_bounds, _identifier, _integer, _label, _reserved, _smallest_unsigned, _wire_bits

_FLAG_WIRE = frozenset(
    {
        *SUBBYTE_WIDTHS,
        WireType.UINT8,
        WireType.UINT16,
        WireType.UINT24,
        WireType.UINT32,
        WireType.UINT48,
        WireType.UINT64,
        WireType.BOOLEAN8,
        WireType.BOOLEAN16,
        WireType.BOOLEAN24,
        WireType.BOOLEAN32,
    }
)


_REAL_WIRE = frozenset({WireType.MEDFLOAT16, WireType.MEDFLOAT32, WireType.FLOAT32})


# load_integer stores a uint64 member in int64 and rejects the high bit.
_MAX_FLAG_BIT = 62


def _enumerator(
    field: ScalarField,
    entry: GssNamedValue,
    *,
    flags: bool,
    width: int,
    used_names: set[str],
) -> Enumerator | Unsupported | None:
    number = _integer(entry.raw)
    if number is None:
        if _reserved(entry.description):
            return None
        return Unsupported(rule=_RULE, detail=f"{field.name} value {entry.raw!r} is not an integer")
    if flags and _reserved(entry.description):
        return None
    if flags:
        if number < 0 or number >= width or number > _MAX_FLAG_BIT:
            return Unsupported(rule=_RULE, detail=f"{field.name} bit {number} does not fit")
        number = 1 << number
    label = _label(entry.description, flags=flags)
    name = _identifier(label)
    if isinstance(name, Unsupported):
        return name
    if name in used_names:
        name = f"{name}_{number}"
    if name in used_names:
        return Unsupported(rule=_RULE, detail=f"duplicate enumerator name '{name}'")
    used_names.add(name)
    if number < field.minimum or number > field.maximum:
        return Unsupported(rule=_RULE, detail=f"{field.name} value {number} is outside the field range")
    return Enumerator(name=name, value=number)


def closed_value_table(table: GssValueTable) -> bool:
    """Return whether every non-reserved entry is one discrete code.

    Args:
        table: Raw GSS value table.

    Returns:
        True when the table is an enumeration. A reserved span may sit beside the codes.
    """
    saw_code = False
    for entry in table.entries:
        if entry.kind != "value":
            return False
        if _integer(entry.raw) is not None:
            saw_code = True
            continue
        if not _reserved(entry.description):
            return False
    return saw_code


def _reserved_fields(
    field: ScalarField,
    table: GssValueTable,
    width: int,
) -> tuple[ScalarField, ...] | Unsupported:
    """Build one integer field per reserved run.

    The integer is the smallest unsigned width that can hold the run. Named flag
    bits stay on ``field``.
    """
    spans: list[tuple[int, int]] = []
    named: set[int] = set()
    for entry in table.entries:
        if not _reserved(entry.description):
            number = _integer(entry.raw)
            if number is not None:
                named.add(number)
            continue
        bounds = _bit_bounds(entry.raw)
        if bounds is None:
            return Unsupported(rule=_RULE, detail=f"{field.name} reserved value {entry.raw!r} is not a bit span")
        start, end = bounds
        if start < 0 or end >= width:
            return Unsupported(rule=_RULE, detail=f"{field.name} reserved bit {entry.raw} does not fit")
        if any(bit in named for bit in range(start, end + 1)):
            return Unsupported(rule=_RULE, detail=f"{field.name} reserved bit {entry.raw} overlaps a named bit")
        spans.append((start, end))
    spans.sort()
    for previous, current in pairwise(spans):
        if current[0] <= previous[1]:
            return Unsupported(rule=_RULE, detail=f"{field.name} reserved spans overlap")
    fields: list[ScalarField] = []
    for start, end in spans:
        bit_width = end - start + 1
        name = f"{field.name}_reserved" if len(spans) == 1 else f"{field.name}_reserved_{start}"
        fields.append(
            ScalarField(
                name=name,
                wire_type=_smallest_unsigned(bit_width),
                minimum=0,
                maximum=(1 << bit_width) - 1,
                description=field.description,
                bit_offset=start,
                bit_width=bit_width,
            )
        )
    return tuple(fields)


def _attach_reserved(
    named: ScalarField,
    field: ScalarField,
    table: GssValueTable,
    width: int,
    *,
    flags: bool,
) -> ScalarField | tuple[ScalarField, ...] | Unsupported:
    if not flags:
        return named
    reserved = _reserved_fields(field, table, width)
    if isinstance(reserved, Unsupported):
        return reserved
    if not reserved:
        return named
    return (named, *reserved)


def _named_value_width(field: ScalarField, table: GssValueTable) -> int | Unsupported | None:
    """Validate table compatibility; None means the table defines no closed code set."""
    kinds = {entry.kind for entry in table.entries}
    if len(kinds) != 1:
        return Unsupported(rule=_RULE, detail=f"{field.name} mixes bit and value entries")
    flags = "bit" in kinds
    if not flags and not closed_value_table(table):
        return None
    if field.wire_type is WireType.UTF8 or field.wire_type in _REAL_WIRE or field.transform is not None:
        return Unsupported(rule=_RULE, detail=f"{field.name} cannot carry named constants")
    if flags and field.wire_type not in _FLAG_WIRE:
        return Unsupported(rule=_RULE, detail=f"{field.name} flags require an unsigned wire")
    width = _wire_bits(field.wire_type)
    if width is None:
        return Unsupported(rule=_RULE, detail=f"{field.name} has no integer width")
    return width


def _apply_codes(
    field: ScalarField, table: GssValueTable, width: int
) -> ScalarField | tuple[ScalarField, ...] | Unsupported:
    """Attach an ordinary table whose compatibility has already been checked."""
    flags = table.entries[0].kind == "bit"
    enumerators: list[Enumerator] = []
    used_names: set[str] = set()
    for entry in table.entries:
        built = _enumerator(field, entry, flags=flags, width=width, used_names=used_names)
        if isinstance(built, Unsupported):
            return built
        if built is not None:
            enumerators.append(built)
    if not enumerators:
        if not flags:
            return field
        reserved_runs = _reserved_fields(field, table, width)
        if isinstance(reserved_runs, Unsupported):
            return reserved_runs
        # No named bits: the flags word is entirely RFU, so encode may only send zero.
        return with_rfu(with_range(field, 0, 0))
    named = ScalarField(
        name=field.name,
        wire_type=field.wire_type,
        minimum=field.minimum,
        maximum=field.maximum,
        description=field.description,
        transform=field.transform,
        unit=field.unit,
        sentinels=field.sentinels,
        utf8_capacity=field.utf8_capacity,
        enumerators=tuple(enumerators),
        value_set=ValueSet.FLAGS if flags else ValueSet.ENUMERATION,
        uuid_kind=field.uuid_kind,
        bit_offset=field.bit_offset,
        bit_width=field.bit_width,
        presence=field.presence,
        array=field.array,
        rfu=field.rfu,
    )
    return _attach_reserved(named, field, table, width, flags=flags)


def apply_code_values(field: ScalarField, table: GssValueTable) -> ScalarField | tuple[ScalarField, ...] | Unsupported:
    """Attach ordinary enumerators and reserved runs from a GSS value table.

    Args:
        field: Field already parsed from the structure entry.
        table: Raw discrete codes or single-bit flags for that field.

    Returns:
        A named field, a tuple including reserved runs, a flags field constrained
        to zero when the bit table has no named bits, the unchanged field for a
        table with no closed code set, or an unsupported result.
    """
    width = _named_value_width(field, table)
    if isinstance(width, Unsupported):
        return width
    return field if width is None else _apply_codes(field, table, width)
