"""Sub-byte unsigned wire types ``uintN`` for ``N`` below 8."""

from __future__ import annotations

from tools.gss_ir.v1 import SUBBYTE_WIDTHS, WireType

from .result import Unsupported

_RULE = "subbyte"
_WIRES = {wire.value: wire for wire in SUBBYTE_WIDTHS}


def parse_subbyte_type(type_text: str) -> WireType | None:
    """Accept ``uintN`` when ``N`` is a sub-byte width.

    Args:
        type_text: Raw ``type`` string.

    Returns:
        The wire type, or ``None`` for any other spelling.
    """
    return _WIRES.get(type_text.strip())


def parse_subbyte_size(size: str, wire: WireType) -> int | Unsupported:
    """Accept a size equal to the bit width.

    Args:
        size: Raw ``size`` string.
        wire: Sub-byte wire type already accepted for this field.

    Returns:
        The width in bits, or an unsupported result.
    """
    bits = SUBBYTE_WIDTHS[wire]
    if size != str(bits):
        return Unsupported(rule=_RULE, detail=f"size {size!r} disagrees with {wire.value}")
    return bits


def subbyte_domain(wire: WireType) -> tuple[int, int]:
    """Return every value of a sub-byte unsigned field.

    Args:
        wire: Sub-byte wire type.

    Returns:
        Inclusive raw minimum and maximum.
    """
    bits = SUBBYTE_WIDTHS[wire]
    return (0, (1 << bits) - 1)
