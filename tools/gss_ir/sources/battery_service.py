"""Read Battery Service 1.1 Table 3.1 characteristic names from retained text."""

from __future__ import annotations

from pathlib import Path

from .errors import GssSourceError

_TABLE_PATH = Path("tools/gss_ir/sources/battery_service_1_1_table_3_1.txt")
_DESCRIPTOR_MARK = "descriptor"


def battery_service_table_path(root: Path) -> Path:
    """Return the retained Battery Service 1.1 Table 3.1 characteristic list.

    Args:
        root: Repository root.

    Returns:
        Path of the retained table extract.
    """
    return root / _TABLE_PATH


def read_battery_service_table_3_1_names(path: Path) -> tuple[str, ...]:
    """Read characteristic names from the retained Battery Service 1.1 Table 3.1 extract.

    Args:
        path: Text file with one Table 3.1 characteristic name per line.

    Returns:
        Characteristic names in table order.

    Raises:
        GssSourceError: If the file is empty, a name repeats, or a descriptor row is present.
        OSError: If the file cannot be read.
    """
    names: list[str] = []
    seen: set[str] = set()
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if _DESCRIPTOR_MARK in line.lower():
            raise GssSourceError(f"{path.name} line {line_number} is a descriptor, not a characteristic")
        if line in seen:
            raise GssSourceError(f"{path.name} duplicate characteristic name {line}")
        seen.add(line)
        names.append(line)
    if not names:
        raise GssSourceError(f"{path.name} has no Battery Service characteristic names")
    return tuple(names)
