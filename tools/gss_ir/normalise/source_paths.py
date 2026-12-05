"""Locate characteristic inputs and cache assigned-number maps."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from tools.gss_ir.sources import GssSourceError, read_characteristic, read_characteristic_uuids, read_unit_uuids

_GSS_DIRECTORY = Path("bluetooth_sig/gss")


# Characteristic documents for identifiers the SIG GSS repository lacks, or that need replacing.
_SUPPLEMENT_DIRECTORY = Path("tools/gss_ir/gss_supplement")


_CHARACTERISTIC_UUIDS = Path("bluetooth_sig/assigned_numbers/uuids/characteristic_uuids.yaml")


_UNIT_UUIDS = Path("bluetooth_sig/assigned_numbers/uuids/units.yaml")


def repository_root() -> Path:
    """Return the repository root that contains this package.

    Returns:
        Absolute repository path.
    """
    return Path(__file__).resolve().parents[3]


def _relative(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


@lru_cache(maxsize=4)
def _paths_by_identifier(root: str) -> dict[str, str]:
    base = Path(root)
    found: dict[str, str] = {}
    for path in iter_characteristic_paths(base):
        try:
            characteristic = read_characteristic(path, source_path=_relative(path, base))
        except (GssSourceError, OSError):
            continue
        found.setdefault(characteristic.identifier, str(path))
    return found


@lru_cache(maxsize=4)
def _assigned_numbers(root: str) -> tuple[dict[str, int], dict[str, int]]:
    base = Path(root)
    return (
        read_characteristic_uuids(base / _CHARACTERISTIC_UUIDS),
        read_unit_uuids(base / _UNIT_UUIDS),
    )


def iter_characteristic_paths(root: Path | None = None) -> tuple[Path, ...]:
    """Return characteristic YAML paths in path order.

    A document in ``tools/gss_ir/gss_supplement`` replaces the SIG document of the
    same file name and adds a characteristic the SIG repository lacks.

    Args:
        root: Repository root.

    Returns:
        Sorted paths of ``org.bluetooth.characteristic.*.yaml``.
    """
    repo = repository_root() if root is None else root
    pattern = "org.bluetooth.characteristic.*.yaml"
    documents = {path.name: path for path in (repo / _GSS_DIRECTORY).glob(pattern)}
    documents.update({path.name: path for path in (repo / _SUPPLEMENT_DIRECTORY).glob(pattern)})
    return tuple(sorted(documents.values()))
