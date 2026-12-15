"""Read one advertising-data YAML file without interpreting phrases."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .errors import GssSourceError
from .structure import GssField, GssStructure, GssValueTable, load_gss_yaml, read_structure

_AD_TYPE_MAX = 0xFF


@dataclass(frozen=True, kw_only=True)
class GssAdType:
    """Advertising-data metadata, its assigned value, and ordered structure fields."""

    identifier: str
    name: str
    description: str
    value: int
    fields: tuple[GssField, ...]
    source_path: str
    value_tables: tuple[GssValueTable, ...] = ()
    defined_names: tuple[str, ...] = ()


def _ad_value(value: object, source_path: str) -> int:
    if isinstance(value, bool):
        raise GssSourceError(f"{source_path} ad_type value must be an 8-bit assigned number")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str):
        token = value.strip()
        base = 16 if token.lower().startswith("0x") else 10
        try:
            number = int(token, base)
        except ValueError as error:
            raise GssSourceError(f"{source_path} ad_type value must be an 8-bit assigned number") from error
    else:
        raise GssSourceError(f"{source_path} ad_type value must be an 8-bit assigned number")
    if number < 0 or number > _AD_TYPE_MAX:
        raise GssSourceError(f"{source_path} ad_type value is outside the 8-bit range")
    return number


def _ad_type(parsed: GssStructure, value: int) -> GssAdType:
    return GssAdType(
        identifier=parsed.identifier,
        name=parsed.name,
        description=parsed.description,
        value=value,
        fields=parsed.fields,
        source_path=parsed.source_path,
        value_tables=parsed.value_tables,
        defined_names=parsed.defined_names,
    )


def read_ad_type(path: Path, *, source_path: str) -> GssAdType:
    """Decode one advertising-data file.

    Args:
        path: Filesystem path of the YAML file.
        source_path: Repository-relative path recorded with the document.

    Returns:
        Raw advertising-data structure, including its assigned ``value``.

    Raises:
        GssSourceError: If the file is not one ``ad_type`` mapping, or ``value`` is not an 8-bit number.
        OSError: If the file cannot be read.
    """
    loaded = load_gss_yaml(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict) or not isinstance(loaded.get("ad_type"), dict):
        raise GssSourceError(f"{source_path} has no ad_type mapping")
    body = loaded["ad_type"]
    return _ad_type(read_structure(body, source_path), _ad_value(body.get("value"), source_path))
