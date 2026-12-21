"""Read Service Data remainder layouts that retained text defines completely."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .assigned_number import parse_assigned_number
from .errors import GssSourceError
from .structure import GssField, GssStructure, load_gss_yaml, read_structure

_SERVICE_DATA_DIRECTORY = Path("tools/gss_ir/service_data_supplement")
_SERVICE_DATA_GLOB = "org.bluetooth.service.*.yaml"
_SERVICE_PREFIX = "org.bluetooth.service."


@dataclass(frozen=True, kw_only=True)
class ServiceDataRemainder:
    """One Service Data UUID and the complete remainder structure."""

    identifier: str
    name: str
    uuid: int
    description: str
    fields: tuple[GssField, ...]
    source_path: str
    structure: GssStructure


def service_data_directory(root: Path) -> Path:
    """Return the authored Service Data remainder source directory.

    Args:
        root: Repository root.

    Returns:
        Path of ``tools/gss_ir/service_data_supplement``.
    """
    return root / _SERVICE_DATA_DIRECTORY


def iter_service_data_remainder_paths(root: Path) -> tuple[Path, ...]:
    """Return Service Data remainder source paths.

    Args:
        root: Repository root.

    Returns:
        Sorted paths of ``org.bluetooth.service.*.yaml`` under
        ``tools/gss_ir/service_data_supplement``. A missing directory returns an empty tuple.
    """
    directory = service_data_directory(root)
    if not directory.is_dir():
        return ()
    return tuple(sorted(directory.glob(_SERVICE_DATA_GLOB)))


def read_service_data(path: Path, *, source_path: str) -> ServiceDataRemainder:
    """Decode one Service Data remainder file.

    Args:
        path: Filesystem path of the YAML file.
        source_path: Repository-relative path recorded with the document.

    Returns:
        Raw remainder structure, including its assigned service UUID.

    Raises:
        GssSourceError: If the file is not one ``service_data`` mapping, the
            identifier does not match the filename stem, or ``uuid`` is not a
            16-bit assigned number.
        OSError: If the file cannot be read.
    """
    loaded = load_gss_yaml(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict) or not isinstance(loaded.get("service_data"), dict):
        raise GssSourceError(f"{source_path} has no service_data mapping")
    body = loaded["service_data"]
    structure = read_structure(body, source_path)
    uuid = parse_assigned_number(body.get("uuid"), location=f"{source_path} uuid")
    if structure.identifier != path.stem:
        raise GssSourceError(
            f"{source_path} identifier {structure.identifier!r} does not match filename stem {path.stem!r}"
        )
    if not structure.identifier.startswith(_SERVICE_PREFIX):
        raise GssSourceError(f"{source_path} identifier must use the Bluetooth SIG service prefix")
    return ServiceDataRemainder(
        identifier=structure.identifier,
        name=structure.name,
        uuid=uuid,
        description=structure.description,
        fields=structure.fields,
        source_path=source_path,
        structure=structure,
    )


def read_service_data_remainders(root: Path) -> tuple[ServiceDataRemainder, ...]:
    """Read every authored Service Data remainder document.

    Args:
        root: Repository root that contains ``tools/gss_ir/service_data_supplement``.

    Returns:
        Remainder documents in filename order. An empty or missing directory
        returns an empty tuple.

    Raises:
        GssSourceError: If a file is incomplete, the identifier does not match
            the filename, or an identifier or UUID is duplicated.
        OSError: If a source file cannot be read.
    """
    rows: list[ServiceDataRemainder] = []
    seen_ids: set[str] = set()
    seen_uuids: set[int] = set()
    for path in iter_service_data_remainder_paths(root):
        source_path = path.resolve().relative_to(root.resolve()).as_posix()
        row = read_service_data(path, source_path=source_path)
        if row.identifier in seen_ids:
            raise GssSourceError(f"{source_path} duplicate identifier {row.identifier}")
        if row.uuid in seen_uuids:
            raise GssSourceError(f"{source_path} duplicate UUID 0x{row.uuid:04X}")
        seen_ids.add(row.identifier)
        seen_uuids.add(row.uuid)
        rows.append(row)
    return tuple(rows)
