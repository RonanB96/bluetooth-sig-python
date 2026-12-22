"""Recognise and validate lines describing codes and bits in a packed group."""

from __future__ import annotations

import re
from dataclasses import dataclass

from tools.gss_ir.sources.gss import GssNamedValue

from .result import Unsupported
from .value_names import _RULE, _reserved

_PACKED_TOKEN = re.compile(r"0b[01]+|0x[0-9A-Fa-f]+|\d+")


_PACKED_CODE = re.compile(r"(0b[01]+|0x[0-9A-Fa-f]+|\d+)\s*=\s*(.+)")


_PACKED_BIT = re.compile(r"Bit\s+(\d+)\s*[:=]\s*(\S.*)", re.IGNORECASE)


_PACKED_RESERVED_RANGE = re.compile(r"(0b[01]+|0x[0-9A-Fa-f]+|\d+)\s*[\u2013\u2014-]\s*(0b[01]+|0x[0-9A-Fa-f]+|\d+)")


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
    seen_recognised = False
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        for recognise in _GROUP_RECOGNISERS:
            result = recognise(line, width)
            if result is not None:
                break
        else:
            # Intro prose may precede the first code. Trailing prose stays rejected.
            if prose_allowed or not seen_recognised:
                continue
            return Unsupported(rule=_RULE, detail=f"unrecognised group line {line!r}")
        if isinstance(result, Unsupported):
            return result
        seen_recognised = True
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
