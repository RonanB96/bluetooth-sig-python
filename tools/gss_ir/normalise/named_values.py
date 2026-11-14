"""GSS value tables become enumerations, flags and packed integer slices."""

from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import pairwise

from tools.gss_ir.sources.gss import GssNamedValue, GssValueTable
from tools.gss_ir.v1 import BITS_PER_OCTET, WIRE_SIZE_BYTES, Enumerator, ScalarField, ValueSet, WireType

from .field_name import parse_field_name
from .result import Unsupported

_RULE = "named_values"
_NUMBER = r"(?:0x[0-9A-Fa-f]+|-?\d+)"
_RANGE = re.compile(rf"{_NUMBER}\s*[\u2013\u2014-]\s*{_NUMBER}")
_EXACT_INTEGER = re.compile(_NUMBER)
# These names are reserved in C or C++, so they cannot be an enumerator identifier.
_CPP_KEYWORDS = frozenset(
    {
        "alignas",
        "alignof",
        "and",
        "and_eq",
        "asm",
        "auto",
        "bitand",
        "bitor",
        "bool",
        "break",
        "case",
        "catch",
        "char",
        "char8_t",
        "char16_t",
        "char32_t",
        "class",
        "compl",
        "concept",
        "const",
        "consteval",
        "constexpr",
        "constinit",
        "const_cast",
        "continue",
        "co_await",
        "co_return",
        "co_yield",
        "decltype",
        "default",
        "delete",
        "do",
        "double",
        "dynamic_cast",
        "else",
        "enum",
        "explicit",
        "export",
        "extern",
        "false",
        "float",
        "for",
        "friend",
        "goto",
        "if",
        "inline",
        "int",
        "long",
        "mutable",
        "namespace",
        "new",
        "noexcept",
        "not",
        "not_eq",
        "nullptr",
        "operator",
        "or",
        "or_eq",
        "private",
        "protected",
        "public",
        "register",
        "reinterpret_cast",
        "requires",
        "restrict",
        "return",
        "short",
        "signed",
        "sizeof",
        "static",
        "static_assert",
        "static_cast",
        "struct",
        "switch",
        "template",
        "this",
        "thread_local",
        "throw",
        "true",
        "try",
        "typedef",
        "typeid",
        "typename",
        "union",
        "unsigned",
        "using",
        "virtual",
        "void",
        "volatile",
        "wchar_t",
        "while",
        "xor",
        "xor_eq",
    }
)
_FLAG_WIRE = frozenset(
    {
        WireType.UINT1,
        WireType.UINT2,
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
_PACKED_TOKEN = re.compile(r"0b[01]+|0x[0-9A-Fa-f]+|\d+")
_PACKED_CODE = re.compile(r"(0b[01]+|0x[0-9A-Fa-f]+|\d+)\s*=\s*(.+)")
_PACKED_RANGE = re.compile(r"(.+?):\s*(\d+)\s+to\s+(\d+)")
_PACKED_BIT = re.compile(r"Bit\s+(\d+)\s*[:=]\s*(\S.*)", re.IGNORECASE)
_PACKED_RESERVED_RANGE = re.compile(r"(0b[01]+|0x[0-9A-Fa-f]+|\d+)\s*[\u2013\u2014-]\s*(0b[01]+|0x[0-9A-Fa-f]+|\d+)")


def _smallest_unsigned(width: int) -> WireType:
    if width <= BITS_PER_OCTET:
        return WireType.UINT8
    if width <= BITS_PER_OCTET * 2:
        return WireType.UINT16
    if width <= BITS_PER_OCTET * 4:
        return WireType.UINT32
    return WireType.UINT64


def _bit_bounds(raw: str) -> tuple[int, int] | None:
    if _RANGE.fullmatch(raw) is None:
        number = _integer(raw)
        if number is None:
            return None
        return number, number
    parts = re.split(r"\s*[\u2013\u2014-]\s*", raw)
    try:
        start_text, end_text = parts
    except ValueError:
        return None
    start = _integer(start_text)
    end = _integer(end_text)
    if start is None or end is None or end < start:
        return None
    return start, end


def _wire_bits(wire: WireType) -> int | None:
    if wire is WireType.UINT1:
        return 1
    if wire is WireType.UINT2:
        return 2
    width = WIRE_SIZE_BYTES.get(wire)
    if width is None:
        return None
    return width * BITS_PER_OCTET


def _reserved(description: str) -> bool:
    first = description.splitlines()[0].strip().rstrip(":").casefold()
    return first in {"rfu", "reserved"} or first.startswith("reserved") or first.startswith("prohibited")


def _label(description: str, *, flags: bool) -> str:
    first = description.splitlines()[0].strip()
    if flags:
        lowered = first.casefold()
        suffix = " support bit:"
        if lowered.endswith(suffix):
            first = first[: -len(suffix)]
        elif lowered.endswith(" support bit"):
            first = first[: -len(" support bit")]
    return first.rstrip(":").strip()


def _identifier(label: str) -> str | Unsupported:
    name = parse_field_name(label)
    if isinstance(name, Unsupported):
        return Unsupported(rule=_RULE, detail=name.detail)
    if name in _CPP_KEYWORDS:
        name = f"{name}_value"
    return name


def _integer(raw: str) -> int | None:
    if _EXACT_INTEGER.fullmatch(raw) is None:
        return None
    if raw.startswith(("0x", "0X")):
        return int(raw, 16)
    return int(raw, 10)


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


@dataclass(frozen=True)
class _GroupCode:
    value: int
    label: str


@dataclass(frozen=True)
class _GroupBit:
    bit: int
    label: str


@dataclass(frozen=True)
class _GroupReserved:
    low: int
    high: int


@dataclass(frozen=True)
class _GroupOtherReserved:
    """``All other values = Reserved``: every code left undefined."""


_GroupLine = _GroupCode | _GroupBit | _GroupReserved | _GroupOtherReserved


def _group_number(token: str, width: int) -> int | Unsupported:
    """Read one code token of a bit group.

    ``0b`` and ``0x`` fix the base. A bare token is decimal, except that a
    token of exactly ``width`` binary digits whose decimal reading cannot fit
    the slice is binary. When both readings fit and differ the token is
    ambiguous.
    """
    if token.startswith(("0b", "0B")):
        value = int(token, 2)
    elif token.startswith(("0x", "0X")):
        value = int(token, 16)
    else:
        decimal = int(token, 10)
        value = decimal
        if len(token) == width and set(token) <= {"0", "1"}:
            binary = int(token, 2)
            if decimal > (1 << width) - 1:
                value = binary
            elif decimal != binary:
                return Unsupported(rule=_RULE, detail=f"code {token!r} is ambiguous between decimal and binary")
    if value >= 1 << width:
        return Unsupported(rule=_RULE, detail=f"code {token!r} does not fit {width} bits")
    return value


def _recognise_bit_name(line: str, _width: int) -> _GroupLine | Unsupported | None:
    if re.match(r"Bit\b", line, re.IGNORECASE) is None:
        return None
    bit = _PACKED_BIT.fullmatch(line)
    if bit is None:
        return Unsupported(rule=_RULE, detail=f"malformed bit line {line!r}")
    return _GroupBit(bit=int(bit[1]), label=bit[2])


def _recognise_other_reserved(line: str, _width: int) -> _GroupLine | Unsupported | None:
    token, separator, label = line.partition("=")
    if not separator or token.strip().casefold() != "all other values" or not _reserved(label.strip()):
        return None
    return _GroupOtherReserved()


def _recognise_reserved_codes(line: str, width: int) -> _GroupLine | Unsupported | None:
    token, separator, label = line.partition("=")
    if not separator or not _reserved(label.strip()):
        return None
    token = token.strip()
    span = _PACKED_RESERVED_RANGE.fullmatch(token)
    if span is None:
        # A single reserved code stays a named constant (KC-003); the code recogniser takes it.
        return (
            None
            if _PACKED_TOKEN.fullmatch(token) is not None
            else Unsupported(rule=_RULE, detail=f"reserved codes {token!r} are not a code or range")
        )
    low, high = _group_number(span[1], width), _group_number(span[2], width)
    if isinstance(low, Unsupported):
        return low
    if isinstance(high, Unsupported):
        return high
    if high < low:
        return Unsupported(rule=_RULE, detail=f"reserved code range {token!r} is reversed")
    return _GroupReserved(low=low, high=high)


def _recognise_code(line: str, width: int) -> _GroupLine | Unsupported | None:
    code = _PACKED_CODE.fullmatch(line)
    if code is None:
        return None
    value = _group_number(code[1], width)
    if isinstance(value, Unsupported):
        return value
    return _GroupCode(value=value, label=code[2])


# Tried in order; the first recogniser that claims a line decides it.
_GROUP_RECOGNISERS = (_recognise_bit_name, _recognise_other_reserved, _recognise_reserved_codes, _recognise_code)


def _group_lines(lines: list[str], width: int, *, prose_allowed: bool) -> list[_GroupLine] | Unsupported:
    parsed: list[_GroupLine] = []
    for raw in lines:
        line = raw.strip()
        for recognise in _GROUP_RECOGNISERS:
            result = recognise(line, width)
            if result is not None:
                break
        else:
            if prose_allowed:
                continue
            return Unsupported(rule=_RULE, detail=f"unrecognised group line {line!r}")
        if isinstance(result, Unsupported):
            return result
        parsed.append(result)
    return parsed


def _sort_group_lines(
    parsed: list[_GroupLine], name: str, start: int, end: int
) -> tuple[list[GssNamedValue], list[GssNamedValue]] | Unsupported:
    """Split recognised lines into code entries and bit entries, checking reserved code ranges."""
    entries: list[GssNamedValue] = []
    bit_entries: list[GssNamedValue] = []
    reserved_codes: list[tuple[int, int]] = []
    for item in parsed:
        if isinstance(item, _GroupCode):
            label_text = f"value {item.label}" if item.label[0].isdigit() else item.label
            entries.append(GssNamedValue(kind="value", raw=str(item.value), description=label_text))
        elif isinstance(item, _GroupBit):
            if not start <= item.bit <= end:
                return Unsupported(rule=_RULE, detail=f"{name} bit {item.bit} lies outside bits {start}-{end}")
            bit_entries.append(GssNamedValue(kind="bit", raw=str(item.bit - start), description=item.label))
        elif isinstance(item, _GroupReserved):
            if any(item.low <= high and item.high >= low for low, high in reserved_codes):
                return Unsupported(rule=_RULE, detail=f"{name} reserved code range overlaps")
            reserved_codes.append((item.low, item.high))
    values = [int(item.raw) for item in entries]
    bits = [item.raw for item in bit_entries]
    if (
        (entries and bit_entries)
        or len(set(values)) != len(values)
        or len(set(bits)) != len(bits)
        or any(low <= value <= high for value in values for low, high in reserved_codes)
    ):
        return Unsupported(rule=_RULE, detail=f"{name} code mappings overlap or mix codes and bits")
    return entries, bit_entries


def _packed_group(field: ScalarField, entry: GssNamedValue, start: int, end: int) -> ScalarField | Unsupported:
    lines = entry.description.splitlines()
    label = lines[0].rstrip(":")
    ranged = _PACKED_RANGE.fullmatch(label)
    if ranged is not None:
        label = ranged[1]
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
    minimum = 0 if ranged is None else int(ranged[2])
    upper = maximum if ranged is None else int(ranged[3])
    if minimum > upper or upper > maximum:
        return Unsupported(rule=_RULE, detail=f"{name} integer range does not fit the bit slice")
    scalar = ScalarField(name=name, wire_type=wire, minimum=minimum, maximum=upper)
    if entries or bit_entries:
        named = apply_named_values(scalar, GssValueTable(name=label, entries=tuple(entries or bit_entries)))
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
    named = apply_named_values(field, GssValueTable(name=table.name, entries=tuple(singles)))
    if isinstance(named, Unsupported):
        return named
    expanded = named if isinstance(named, tuple) else (named,)
    if expanded[0].value_set is not ValueSet.FLAGS:
        return Unsupported(rule=_RULE, detail=f"{field.name} packed word requires named flag bits")
    return (expanded[0], *sorted((*expanded[1:], *slices), key=lambda item: item.bit_offset))


def apply_named_values(field: ScalarField, table: GssValueTable) -> ScalarField | tuple[ScalarField, ...] | Unsupported:
    """Attach enumerators from one GSS value table.

    Args:
        field: Field already parsed from the structure entry.
        table: Raw codes or bits for that field.

    Returns:
        The field with ``enumeration`` or ``flags`` enumerators, the same field
        when the table names no usable constant, that field followed by one
        integer per reserved run, or an unsupported result.

    A reserved run is not a flag enumerator. It is stored as the smallest
    unsigned integer that holds it. A discrete reserved code stays an
    enumeration constant. Named bit spans become code or integer members of
    the same wire word.
    """
    kinds = {entry.kind for entry in table.entries}
    if len(kinds) != 1:
        return Unsupported(rule=_RULE, detail=f"{field.name} mixes bit and value entries")
    flags = "bit" in kinds
    if not flags and not closed_value_table(table):
        return field
    if field.wire_type is WireType.UTF8 or field.wire_type in _REAL_WIRE or field.transform is not None:
        return Unsupported(rule=_RULE, detail=f"{field.name} cannot carry named constants")
    if flags and field.wire_type not in _FLAG_WIRE:
        return Unsupported(rule=_RULE, detail=f"{field.name} flags require an unsigned wire")
    width = _wire_bits(field.wire_type)
    if width is None:
        return Unsupported(rule=_RULE, detail=f"{field.name} has no integer width")
    if flags and any(_RANGE.fullmatch(entry.raw) and not _reserved(entry.description) for entry in table.entries):
        return _packed_fields(field, table, width)

    enumerators: list[Enumerator] = []
    used_names: set[str] = set()
    for entry in table.entries:
        built = _enumerator(field, entry, flags=flags, width=width, used_names=used_names)
        if isinstance(built, Unsupported):
            return built
        if built is not None:
            enumerators.append(built)
    if not enumerators:
        return field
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
    )
    return _attach_reserved(named, field, table, width, flags=flags)
