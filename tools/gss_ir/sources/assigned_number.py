"""Parse a 16-bit assigned number from SIG YAML."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .errors import GssSourceError

_UUID16_MAX = 0xFFFF
_APPEARANCE_CATEGORY_MAX = 0x3FF
_APPEARANCE_SUBCATEGORY_MAX = 0x3F


def parse_assigned_number(value: object, *, location: str) -> int:
    """Return a 16-bit assigned number.

    Args:
        value: YAML value, either an integer or a decimal or ``0x`` hex string.
        location: Diagnostic name of the value.

    Returns:
        Integer in the closed range 0 to 65535.

    Raises:
        GssSourceError: If the value is not a 16-bit assigned number.
    """
    if isinstance(value, bool):
        raise GssSourceError(f"{location} is not a 16-bit assigned number")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str):
        token = value.strip()
        base = 16 if token.lower().startswith("0x") else 10
        try:
            number = int(token, base)
        except ValueError as error:
            raise GssSourceError(f"{location} is not a 16-bit assigned number") from error
    else:
        raise GssSourceError(f"{location} is not a 16-bit assigned number")
    if number < 0 or number > _UUID16_MAX:
        raise GssSourceError(f"{location} is outside the 16-bit range")
    return number


@dataclass(frozen=True, kw_only=True)
class AssignedUuid:
    """One assigned-number entry that still carries its display name."""

    identifier: str
    name: str
    uuid: int


@dataclass(frozen=True, kw_only=True)
class AssignedName:
    """One display name attached to an exact numeric assignment."""

    value: int
    name: str


def _load_uuid_entries(path: Path, *, key_name: str) -> list[dict[str, object]]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict) or not isinstance(loaded.get("uuids"), list):
        raise GssSourceError(f"{path.name} has no uuid list")
    entries: list[dict[str, object]] = []
    seen: set[str] = set()
    for index, entry in enumerate(loaded["uuids"]):
        if not isinstance(entry, dict):
            raise GssSourceError(f"{path.name} entry {index} must be a mapping")
        identifier = entry.get("id")
        if not isinstance(identifier, str) or not identifier:
            raise GssSourceError(f"{path.name} entry {index} has no id")
        if identifier in seen:
            raise GssSourceError(f"duplicate {key_name} for {identifier}")
        seen.add(identifier)
        entries.append(entry)
    return entries


def _read_named_entries(path: Path, *, list_name: str) -> tuple[AssignedName, ...]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict) or not isinstance(loaded.get(list_name), list):
        raise GssSourceError(f"{path.name} has no {list_name} list")
    records: list[AssignedName] = []
    seen: set[int] = set()
    for index, entry in enumerate(loaded[list_name]):
        if not isinstance(entry, dict):
            raise GssSourceError(f"{path.name} entry {index} must be a mapping")
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            raise GssSourceError(f"{path.name} entry {index} has no name")
        value = parse_assigned_number(entry.get("value"), location=f"{path.name} entry {index} value")
        if value in seen:
            raise GssSourceError(f"{path.name} duplicate value 0x{value:04X}")
        seen.add(value)
        records.append(AssignedName(value=value, name=name.strip()))
    return tuple(records)


def read_company_identifiers(path: Path) -> tuple[AssignedName, ...]:
    """Read exact company identifier values and display names."""
    return _read_named_entries(path, list_name="company_identifiers")


def read_appearance_values(path: Path) -> tuple[AssignedName, ...]:
    """Read Appearance categories and subcategories as exact 16-bit values."""
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict) or not isinstance(loaded.get("appearance_values"), list):
        raise GssSourceError(f"{path.name} has no appearance_values list")
    records: list[AssignedName] = []
    seen: set[int] = set()
    for category_index, entry in enumerate(loaded["appearance_values"]):
        location = f"{path.name} category {category_index}"
        if not isinstance(entry, dict):
            raise GssSourceError(f"{location} must be a mapping")
        category = parse_assigned_number(entry.get("category"), location=f"{location} category")
        if category > _APPEARANCE_CATEGORY_MAX:
            raise GssSourceError(f"{location} category exceeds 10 bits")
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            raise GssSourceError(f"{location} has no name")
        category_value = category << 6
        if category_value in seen:
            raise GssSourceError(f"{path.name} duplicate Appearance value 0x{category_value:04X}")
        seen.add(category_value)
        records.append(AssignedName(value=category_value, name=name.strip()))
        subcategories = entry.get("subcategory", [])
        if not isinstance(subcategories, list):
            raise GssSourceError(f"{location} subcategory must be a list")
        for subcategory_index, subcategory in enumerate(subcategories):
            sub_location = f"{location} subcategory {subcategory_index}"
            if not isinstance(subcategory, dict):
                raise GssSourceError(f"{sub_location} must be a mapping")
            code = parse_assigned_number(subcategory.get("value"), location=f"{sub_location} value")
            if code > _APPEARANCE_SUBCATEGORY_MAX or code == 0:
                raise GssSourceError(f"{sub_location} must be a non-zero 6-bit value")
            sub_name = subcategory.get("name")
            if not isinstance(sub_name, str) or not sub_name.strip():
                raise GssSourceError(f"{sub_location} has no name")
            value = category_value | code
            if value in seen:
                raise GssSourceError(f"{path.name} duplicate Appearance value 0x{value:04X}")
            seen.add(value)
            records.append(AssignedName(value=value, name=sub_name.strip()))
    return tuple(records)


def read_assigned_entries(path: Path, *, key_name: str) -> tuple[AssignedUuid, ...]:
    """Read an assigned-number YAML list, including each display name.

    Args:
        path: YAML file with a ``uuids`` list of ``id``, ``name``, and ``uuid`` entries.
        key_name: Diagnostic name used when an id repeats.

    Returns:
        Entries in file order.

    Raises:
        GssSourceError: If the file is not that list, an id repeats, or a name is missing.
        OSError: If the file cannot be read.
    """
    records: list[AssignedUuid] = []
    seen_values: set[int] = set()
    for entry in _load_uuid_entries(path, key_name=key_name):
        identifier = entry["id"]
        if not isinstance(identifier, str):
            raise GssSourceError(f"{path.name} entry has no id")
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            raise GssSourceError(f"{identifier} has no name")
        uuid = parse_assigned_number(entry.get("uuid"), location=f"{identifier} uuid")
        if uuid in seen_values:
            raise GssSourceError(f"{path.name} duplicate value 0x{uuid:04X}")
        seen_values.add(uuid)
        records.append(
            AssignedUuid(
                identifier=identifier,
                name=name.strip(),
                uuid=uuid,
            )
        )
    return tuple(records)


def read_assigned_uuids(path: Path, *, key_name: str) -> dict[str, int]:
    """Read an assigned-number YAML list.

    Args:
        path: YAML file with a ``uuids`` list of ``id`` and ``uuid`` entries.
        key_name: Diagnostic name used when an id repeats.

    Returns:
        Mapping of identifier to a 16-bit UUID.

    Raises:
        GssSourceError: If the file is not that list, or an id repeats.
        OSError: If the file cannot be read.
    """
    found: dict[str, int] = {}
    for entry in _load_uuid_entries(path, key_name=key_name):
        identifier = entry["id"]
        if not isinstance(identifier, str):
            raise GssSourceError(f"{path.name} entry has no id")
        found[identifier] = parse_assigned_number(entry.get("uuid"), location=f"{identifier} uuid")
    return found
