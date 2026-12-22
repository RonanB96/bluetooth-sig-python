"""Join an ``org.bluetooth.unit.*`` identifier to its assigned number."""

from __future__ import annotations

import re
from collections.abc import Mapping

from tools.gss_ir.v1 import UNIT_PREFIX, UnitRef

from .result import Unsupported

_RULE = "unit"
_UNIT = re.compile(r"org\.bluetooth\.unit\.([A-Za-z0-9_.]+)")
# Whole tokens only. ``kilometer`` and ``milliliter`` are different assigned ids.
_ORTHOGRAPHY = {
    "meter": "metre",
    "metre": "meter",
    "liter": "litre",
    "litre": "liter",
    "second": "seconds",
    "seconds": "second",
}


def _orthographic_candidates(identifier: str) -> list[str]:
    parts = re.split(r"([._])", identifier)
    variant_tokens = [index for index, part in enumerate(parts) if part in _ORTHOGRAPHY]
    candidates: list[str] = []
    for mask in range(1, 1 << len(variant_tokens)):
        rewritten = list(parts)
        for bit, index in enumerate(variant_tokens):
            if mask & (1 << bit):
                rewritten[index] = _ORTHOGRAPHY[rewritten[index]]
        candidates.append("".join(rewritten))
    return candidates


def _lookup_unit(identifier: str, units: Mapping[str, int]) -> UnitRef | Unsupported:
    uuid = units.get(identifier)
    if uuid is not None:
        return UnitRef(identifier=identifier, uuid=uuid)
    matches = [
        (candidate, units[candidate]) for candidate in _orthographic_candidates(identifier) if candidate in units
    ]
    if len(matches) == 1:
        assigned, assigned_uuid = matches[0]
        return UnitRef(identifier=assigned, uuid=assigned_uuid)
    if len(matches) > 1:
        return Unsupported(rule=_RULE, detail=f"ambiguous unit spelling {identifier}")
    return Unsupported(rule=_RULE, detail=f"unknown unit {identifier}")


def parse_unit(description: str, units: Mapping[str, int]) -> UnitRef | Unsupported | None:
    """Extract a unit identifier and join its 16-bit UUID.

    Args:
        description: Raw field description.
        units: Assigned unit numbers keyed by the full unit identifier.

    Returns:
        ``None`` when the description names no unit. The joined unit, or an
        unsupported result when the identifier has no assigned number.
    """
    normalised = re.sub(r"org\.bluetooth\.unit\.\s*", "org.bluetooth.unit.", description)
    identifiers = list(dict.fromkeys(f"{UNIT_PREFIX}{token.rstrip('.')}" for token in _UNIT.findall(normalised)))
    if not identifiers:
        return None
    if len(identifiers) != 1:
        return Unsupported(rule=_RULE, detail="unit reference names more than one unit")
    return _lookup_unit(identifiers[0], units)
