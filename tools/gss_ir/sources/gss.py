"""Read one GSS characteristic YAML file without interpreting phrases."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .errors import GssSourceError
from .structure import (
    STRUCT_TYPE,
    GssField,
    GssNamedValue,
    GssNestedStructure,
    GssStructure,
    GssValueTable,
    load_gss_yaml,
    read_structure,
)

__all__ = [
    "STRUCT_TYPE",
    "GssCharacteristic",
    "GssField",
    "GssNamedValue",
    "GssNestedStructure",
    "GssValueTable",
    "read_characteristic",
]


@dataclass(frozen=True, kw_only=True)
class GssCharacteristic:
    """Characteristic metadata and ordered structure fields."""

    identifier: str
    name: str
    description: str
    fields: tuple[GssField, ...]
    source_path: str
    value_tables: tuple[GssValueTable, ...] = ()
    # Every name under ``fields``, including definitions that carry prose and no values.
    defined_names: tuple[str, ...] = ()
    nested_structures: tuple[GssNestedStructure, ...] = ()


def _characteristic(parsed: GssStructure) -> GssCharacteristic:
    return GssCharacteristic(
        identifier=parsed.identifier,
        name=parsed.name,
        description=parsed.description,
        fields=parsed.fields,
        source_path=parsed.source_path,
        value_tables=parsed.value_tables,
        defined_names=parsed.defined_names,
        nested_structures=parsed.nested_structures,
    )


def read_characteristic(path: Path, *, source_path: str) -> GssCharacteristic:
    """Decode one characteristic file to identifier, name, description, and fields.

    Args:
        path: Filesystem path of the YAML file.
        source_path: Repository-relative path recorded with the document.

    Returns:
        Raw characteristic structure. Field phrases are not interpreted.

    Raises:
        GssSourceError: If the file is not one characteristic mapping.
        OSError: If the file cannot be read.
    """
    loaded = load_gss_yaml(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict) or not isinstance(loaded.get("characteristic"), dict):
        raise GssSourceError(f"{source_path} has no characteristic mapping")
    return _characteristic(read_structure(loaded["characteristic"], source_path))
