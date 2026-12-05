"""Read advertising-data assigned numbers from ``ad_types.yaml``."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .errors import GssSourceError

_AD_TYPE_MAX = 0xFF


@dataclass(frozen=True, kw_only=True)
class AdTypeAssignment:
    """One assigned advertising-data type."""

    value: int
    name: str
    reference: str


def _ad_value(value: object, location: str) -> int:
    if isinstance(value, bool):
        raise GssSourceError(f"{location} is not an 8-bit AD type")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str):
        token = value.strip()
        base = 16 if token.lower().startswith("0x") else 10
        try:
            number = int(token, base)
        except ValueError as error:
            raise GssSourceError(f"{location} is not an 8-bit AD type") from error
    else:
        raise GssSourceError(f"{location} is not an 8-bit AD type")
    if number < 0 or number > _AD_TYPE_MAX:
        raise GssSourceError(f"{location} is outside the 8-bit range")
    return number


def read_ad_types(path: Path) -> dict[int, tuple[AdTypeAssignment, ...]]:
    """Read ``ad_types.yaml`` into a map of assigned value to name and reference.

    This is the only reader of that file. One value can name more than one data type.
    In the assigned file, ``0x10`` is Device ID in EIR and Security Manager TK Value in OOB.

    Args:
        path: ``bluetooth_sig/assigned_numbers/core/ad_types.yaml``.

    Returns:
        Assigned rows in file order, grouped by value.

    Raises:
        GssSourceError: If the file has no ``ad_types`` list, a value repeats a name,
            or a name or reference is missing.
        OSError: If the file cannot be read.
    """
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict) or not isinstance(loaded.get("ad_types"), list):
        raise GssSourceError(f"{path.name} has no ad_types list")
    found: dict[int, list[AdTypeAssignment]] = {}
    for index, entry in enumerate(loaded["ad_types"]):
        if not isinstance(entry, dict):
            raise GssSourceError(f"{path.name} entry {index} must be a mapping")
        location = f"{path.name} entry {index} value"
        value = _ad_value(entry.get("value"), location)
        name = entry.get("name")
        reference = entry.get("reference")
        if not isinstance(name, str) or not name.strip():
            raise GssSourceError(f"{path.name} entry {index} has no name")
        if not isinstance(reference, str) or not reference.strip():
            raise GssSourceError(f"{path.name} entry {index} has no reference")
        assignment = AdTypeAssignment(value=value, name=name.strip(), reference=reference.strip())
        rows = found.setdefault(value, [])
        if any(row.name == assignment.name for row in rows):
            raise GssSourceError(f"{path.name} repeats AD type 0x{value:02X} {assignment.name!r}")
        rows.append(assignment)
    return {value: tuple(rows) for value, rows in found.items()}
