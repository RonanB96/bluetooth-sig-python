"""Read Assigned Numbers permitted-characteristic membership lists."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .errors import GssSourceError

_PERMITTED_GLOB = "*_permitted_characteristics.yaml"
_PROFILES_AND_SERVICES = Path("bluetooth_sig/assigned_numbers/profiles_and_services")
_ALLOWED_DOCUMENT_KEYS = frozenset({"permitted_characteristics"})
_ALLOWED_ROW_KEYS = frozenset({"service", "characteristics"})


@dataclass(frozen=True, kw_only=True)
class PermittedCharacteristics:
    """One service identifier and the characteristic identifiers that YAML permits."""

    service: str
    characteristics: tuple[str, ...]
    source_path: str


def iter_permitted_characteristics_paths(root: Path) -> tuple[Path, ...]:
    """Return every ``*_permitted_characteristics.yaml`` path in file-name order.

    Args:
        root: Repository root that contains the SIG submodule.

    Returns:
        Sorted permitted-characteristics YAML paths.
    """
    directory = root / _PROFILES_AND_SERVICES
    return tuple(sorted(directory.glob(f"**/{_PERMITTED_GLOB}")))


def read_permitted_characteristics(path: Path) -> tuple[PermittedCharacteristics, ...]:
    """Read one permitted-characteristics YAML document.

    Args:
        path: YAML file with a ``permitted_characteristics`` list of ``service`` and
            ``characteristics`` rows.

    Returns:
        Membership rows in file order.

    Raises:
        GssSourceError: If the document is not that list, a required field is missing,
            or a row contains a field the source table does not define.
        OSError: If the file cannot be read.
    """
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise GssSourceError(f"{path.name} is not a mapping")
    extra_document_keys = set(loaded) - _ALLOWED_DOCUMENT_KEYS
    if extra_document_keys:
        extra = ", ".join(sorted(extra_document_keys))
        raise GssSourceError(f"{path.name} has unsupported keys: {extra}")
    rows = loaded.get("permitted_characteristics")
    if not isinstance(rows, list) or not rows:
        raise GssSourceError(f"{path.name} has no permitted_characteristics list")
    records: list[PermittedCharacteristics] = []
    seen_services: set[str] = set()
    for index, row in enumerate(rows):
        records.append(_read_row(path, index, row, seen_services))
    return tuple(records)


def _read_row(
    path: Path,
    index: int,
    row: object,
    seen_services: set[str],
) -> PermittedCharacteristics:
    location = f"{path.name} entry {index}"
    if not isinstance(row, dict):
        raise GssSourceError(f"{location} must be a mapping")
    extra_row_keys = set(row) - _ALLOWED_ROW_KEYS
    if extra_row_keys:
        extra = ", ".join(sorted(str(key) for key in extra_row_keys))
        raise GssSourceError(f"{location} has unsupported keys: {extra}")
    service = row.get("service")
    if not isinstance(service, str) or not service.strip():
        raise GssSourceError(f"{location} has no service")
    service_id = service.strip()
    if service_id in seen_services:
        raise GssSourceError(f"{path.name} duplicate service {service_id}")
    seen_services.add(service_id)
    characteristics = row.get("characteristics")
    if not isinstance(characteristics, list) or not characteristics:
        raise GssSourceError(f"{location} has no characteristics list")
    identifiers: list[str] = []
    seen_characteristics: set[str] = set()
    for characteristic_index, identifier in enumerate(characteristics):
        if not isinstance(identifier, str) or not identifier.strip():
            raise GssSourceError(f"{location} characteristic {characteristic_index} is not an identifier")
        characteristic_id = identifier.strip()
        if characteristic_id in seen_characteristics:
            raise GssSourceError(f"{location} duplicate characteristic {characteristic_id}")
        seen_characteristics.add(characteristic_id)
        identifiers.append(characteristic_id)
    return PermittedCharacteristics(
        service=service_id,
        characteristics=tuple(identifiers),
        source_path=path.as_posix(),
    )
