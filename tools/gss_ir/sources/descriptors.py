"""Read authored GATT descriptor YAML layouts that retained text defines completely."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .assigned_number import parse_assigned_number
from .errors import GssSourceError
from .structure import GssField, GssStructure, load_gss_yaml, read_structure

_DESCRIPTOR_DIRECTORY = Path("tools/gss_ir/descriptor_supplement")
_DESCRIPTOR_GLOB = "org.bluetooth.descriptor.*.yaml"
_DESCRIPTOR_PREFIX = "org.bluetooth.descriptor."


@dataclass(frozen=True, kw_only=True)
class GattDescriptor:
    """One assigned descriptor UUID and the complete layout structure."""

    identifier: str
    name: str
    uuid: int
    description: str
    fields: tuple[GssField, ...]
    source_path: str
    structure: GssStructure


def descriptor_directory(root: Path) -> Path:
    """Return the authored GATT descriptor source directory.

    Args:
        root: Repository root.

    Returns:
        Path of ``tools/gss_ir/descriptor_supplement``.
    """
    return root / _DESCRIPTOR_DIRECTORY


def iter_descriptor_paths(root: Path) -> tuple[Path, ...]:
    """Return GATT descriptor source paths.

    Args:
        root: Repository root.

    Returns:
        Sorted paths of ``org.bluetooth.descriptor.*.yaml`` under
        ``tools/gss_ir/descriptor_supplement``. A missing directory returns an empty tuple.
    """
    directory = descriptor_directory(root)
    if not directory.is_dir():
        return ()
    return tuple(sorted(directory.glob(_DESCRIPTOR_GLOB)))


def read_descriptor(path: Path, *, source_path: str) -> GattDescriptor:
    """Decode one GATT descriptor layout file.

    Args:
        path: Filesystem path of the YAML file.
        source_path: Repository-relative path recorded with the document.

    Returns:
        Raw descriptor structure, including its assigned UUID.

    Raises:
        GssSourceError: If the file is not one ``descriptor`` mapping, the
            identifier does not match the filename stem, or ``uuid`` is not a
            16-bit assigned number.
        OSError: If the file cannot be read.
    """
    loaded = load_gss_yaml(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict) or not isinstance(loaded.get("descriptor"), dict):
        raise GssSourceError(f"{source_path} has no descriptor mapping")
    body = loaded["descriptor"]
    structure = read_structure(body, source_path)
    uuid = parse_assigned_number(body.get("uuid"), location=f"{source_path} uuid")
    if structure.identifier != path.stem:
        raise GssSourceError(
            f"{source_path} identifier {structure.identifier!r} does not match filename stem {path.stem!r}"
        )
    if not structure.identifier.startswith(_DESCRIPTOR_PREFIX):
        raise GssSourceError(f"{source_path} identifier must use the Bluetooth SIG descriptor prefix")
    return GattDescriptor(
        identifier=structure.identifier,
        name=structure.name,
        uuid=uuid,
        description=structure.description,
        fields=structure.fields,
        source_path=source_path,
        structure=structure,
    )


def read_descriptors(root: Path) -> tuple[GattDescriptor, ...]:
    """Read every authored GATT descriptor document.

    Args:
        root: Repository root that contains ``tools/gss_ir/descriptor_supplement``.

    Returns:
        Descriptor documents in filename order. An empty or missing directory
        returns an empty tuple.

    Raises:
        GssSourceError: If a file is incomplete, the identifier does not match
            the filename, or an identifier or UUID is duplicated.
        OSError: If a source file cannot be read.
    """
    rows: list[GattDescriptor] = []
    seen_ids: set[str] = set()
    seen_uuids: set[int] = set()
    for path in iter_descriptor_paths(root):
        source_path = path.resolve().relative_to(root.resolve()).as_posix()
        row = read_descriptor(path, source_path=source_path)
        if row.identifier in seen_ids:
            raise GssSourceError(f"{source_path} duplicate identifier {row.identifier}")
        if row.uuid in seen_uuids:
            raise GssSourceError(f"{source_path} duplicate UUID 0x{row.uuid:04X}")
        seen_ids.add(row.identifier)
        seen_uuids.add(row.uuid)
        rows.append(row)
    return tuple(rows)
