"""Fixed UUID source spellings mapped to ordinary IR wire widths."""

from __future__ import annotations

from tools.gss_ir.v1 import UuidKind, WireType

_FIXED_UUIDS = {
    "uuid16": (WireType.UINT16, UuidKind.UUID16),
    "uuid32": (WireType.UINT32, UuidKind.UUID32),
    "uuid128": (WireType.UINT128, UuidKind.UUID128),
}


def fixed_uuid(type_text: str) -> tuple[WireType, UuidKind] | None:
    """Return the generic wire type and public UUID kind for a fixed source UUID."""
    return _FIXED_UUIDS.get(type_text.strip())
