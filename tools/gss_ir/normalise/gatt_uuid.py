"""The ``gatt_uuid`` wire type."""

from __future__ import annotations

import re

from .result import Unsupported

_RULE = "gatt_uuid"
GATT_UUID_TYPE = "gatt_uuid"
# GSS writes the two lengths as ``2 or 16``. A 16-bit UUID is exactly 2 octets and a 128-bit UUID exactly 16
# (Core Specification 6.3, Volume 3, Part G, Section 2.5.4).
_SIZE = re.compile(r"2 or 16\Z")


def is_gatt_uuid_type(type_text: str) -> bool:
    """Return whether ``type_text`` names the ``gatt_uuid`` type."""
    return type_text.strip() == GATT_UUID_TYPE


def parse_gatt_uuid_size(size: str) -> Unsupported | None:
    """Accept the size ``2 or 16``.

    Args:
        size: Raw ``size`` string of a ``gatt_uuid`` field.

    Returns:
        ``None`` when the size is accepted, or an unsupported result.
    """
    if _SIZE.fullmatch(size.strip()) is None:
        return Unsupported(rule=_RULE, detail=f"gatt_uuid size {size!r} is not '2 or 16'")
    return None
