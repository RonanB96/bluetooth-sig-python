"""Shared naming, integer-token and bit-span rules for GSS value tables."""

from __future__ import annotations

import re

from tools.gss_ir.v1 import BITS_PER_OCTET, SUBBYTE_WIDTHS, WIRE_SIZE_BYTES, WireType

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
    if wire in SUBBYTE_WIDTHS:
        return SUBBYTE_WIDTHS[wire]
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


def _leading_number(label: str) -> bool:
    """A label whose first letter or digit is a digit, after leading punctuation."""
    stripped = re.sub(r"^[^A-Za-z0-9]+", "", label.strip())
    return stripped[:1].isdigit()


def _identifier(label: str) -> str | Unsupported:
    name = parse_field_name(label)
    # Packed lines already write ``value `` in front of a digit. ``3G`` and ``<0.1m`` do not.
    if isinstance(name, Unsupported) and _leading_number(label):
        name = parse_field_name(f"value {label}")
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
