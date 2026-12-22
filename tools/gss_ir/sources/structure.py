"""Read the shared GSS structure grammar without interpreting phrases."""

from __future__ import annotations

from dataclasses import dataclass

import yaml

from .errors import GssSourceError

STRUCT_TYPE = "struct"

# PyYAML 6 safe_load follows YAML 1.1, which resolves yes/no/on/off as booleans.
# YAML 1.2.2 core schema resolves only true/false (10.3.2 Tag Resolution).
_YAML11_BOOL_TAG = "tag:yaml.org,2002:bool"
_YAML11_BOOL_KEYS = frozenset("yYnNoO")


def _core_schema_resolvers() -> dict[str, list[tuple[str, object]]]:
    resolvers: dict[str, list[tuple[str, object]]] = {}
    for key, entries in yaml.SafeLoader.yaml_implicit_resolvers.items():
        kept = entries
        if key in _YAML11_BOOL_KEYS:
            kept = [entry for entry in entries if entry[0] != _YAML11_BOOL_TAG]
        resolvers[key] = list(kept)
    return resolvers


class _GssLoader(yaml.SafeLoader):
    """Safe loader that leaves yes/no/on/off as text."""


_GssLoader.yaml_implicit_resolvers = _core_schema_resolvers()


def load_gss_yaml(text: str) -> object:
    """Load GSS YAML, leaving ``yes``/``no``/``on``/``off`` as text."""
    return yaml.load(text, Loader=_GssLoader)


@dataclass(frozen=True, kw_only=True)
class GssField:
    """One structure entry with its raw SIG strings."""

    field: str
    type_text: str
    size: str
    description: str
    size_in_bits: bool = False


@dataclass(frozen=True, kw_only=True)
class GssNamedValue:
    """One raw ``value`` or ``bit`` entry from a GSS field table."""

    kind: str
    raw: str
    description: str


@dataclass(frozen=True, kw_only=True)
class GssValueTable:
    """Named codes or bits for one field, still as SIG text."""

    name: str
    entries: tuple[GssNamedValue, ...]


@dataclass(frozen=True, kw_only=True)
class GssNestedStructure:
    """One field table whose values are inner structure entries."""

    name: str
    fields: tuple[GssField, ...]
    size_in_bits: bool = False
    value_tables: tuple[GssValueTable, ...] = ()
    defined_names: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class GssStructure:
    """Identifier, name, description, and ordered structure fields."""

    identifier: str
    name: str
    description: str
    fields: tuple[GssField, ...]
    source_path: str
    value_tables: tuple[GssValueTable, ...] = ()
    # Every name under ``fields``, including definitions that carry prose and no values.
    defined_names: tuple[str, ...] = ()
    nested_structures: tuple[GssNestedStructure, ...] = ()


def _require_text(value: object, location: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise GssSourceError(f"{location} must be text")
    return value.strip()


def _raw_size(value: object) -> str:
    if isinstance(value, bool):
        raise GssSourceError("field size must be text")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return value.strip()
    raise GssSourceError("field size must be text")


def _raw_token(value: object, location: str) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise GssSourceError(f"{location} must be text")
    return str(value).strip()


def _entry_description(item: dict[str, object], location: str) -> str:
    description = item.get("description", "")
    if description is None:
        description = ""
    if not isinstance(description, str):
        raise GssSourceError(f"{location} description must be text")
    return description.strip()


def _named_entries(values: list[object], *, location_prefix: str) -> tuple[GssNamedValue, ...]:
    named: list[GssNamedValue] = []
    for value_index, item in enumerate(values):
        location = f"{location_prefix} {value_index}"
        if not isinstance(item, dict):
            raise GssSourceError(f"{location} must be a mapping")
        has_bit = "bit" in item
        has_value = "value" in item
        if has_bit and has_value:
            raise GssSourceError(f"{location} has both bit and value")
        if not has_bit and not has_value:
            continue
        kind = "bit" if has_bit else "value"
        named.append(
            GssNamedValue(
                kind=kind,
                raw=_raw_token(item["bit"] if has_bit else item["value"], location),
                description=_entry_description(item, location),
            )
        )
    return tuple(named)


def _nested_fields(values: list[object], *, size_in_bits: bool, location_prefix: str) -> tuple[GssField, ...]:
    fields: list[GssField] = []
    for index, item in enumerate(values):
        location = f"{location_prefix} {index}"
        if not isinstance(item, dict):
            raise GssSourceError(f"{location} must be a mapping")
        type_value = item.get("data_type", item.get("type"))
        fields.append(
            GssField(
                field=_require_text(item.get("field"), f"{location} field"),
                type_text=_require_text(type_value, f"{location} type"),
                size=_raw_size(item.get("size")),
                size_in_bits=size_in_bits,
                description=_entry_description(item, location),
            )
        )
    return tuple(fields)


def _values_are_nested(values: list[object]) -> bool:
    return any(isinstance(item, dict) and "field" in item for item in values)


def _read_table_list(body: dict[str, object], key: str) -> list[object]:
    raw = body.get(key)
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise GssSourceError(f"{key} must be a list")
    return raw


def _read_value_tables(body: dict[str, object]) -> tuple[GssValueTable, ...]:
    tables: list[GssValueTable] = []
    for index, entry in enumerate(_read_table_list(body, "fields")):
        if not isinstance(entry, dict):
            raise GssSourceError(f"fields entry {index} must be a mapping")
        values = entry.get("values")
        if values is None:
            continue
        if not isinstance(values, list):
            raise GssSourceError(f"fields entry {index} values must be a list")
        if _values_are_nested(values):
            continue
        named = _named_entries(values, location_prefix=f"fields entry {index} value")
        if named:
            tables.append(
                GssValueTable(
                    name=_require_text(entry.get("name"), f"fields entry {index} name"),
                    entries=named,
                )
            )
    return tuple(tables)


def _read_named_tables(entries: list[object], *, location_prefix: str) -> tuple[GssValueTable, ...]:
    tables: list[GssValueTable] = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise GssSourceError(f"{location_prefix} {index} must be a mapping")
        values = entry.get("values")
        if values is None:
            continue
        if not isinstance(values, list):
            raise GssSourceError(f"{location_prefix} {index} values must be a list")
        if _values_are_nested(values):
            continue
        named = _named_entries(values, location_prefix=f"{location_prefix} {index} value")
        if named:
            tables.append(
                GssValueTable(
                    name=_require_text(entry.get("name"), f"{location_prefix} {index} name"),
                    entries=named,
                )
            )
    return tuple(tables)


def _subfield_entries(entry: dict[str, object]) -> list[object]:
    raw = entry.get("subfields")
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise GssSourceError("subfields must be a list")
    return raw


def _read_nested_structures(body: dict[str, object]) -> tuple[GssNestedStructure, ...]:
    nested: list[GssNestedStructure] = []
    for index, entry in enumerate(_read_table_list(body, "fields")):
        if not isinstance(entry, dict):
            raise GssSourceError(f"fields entry {index} must be a mapping")
        values = entry.get("values")
        if not isinstance(values, list) or not _values_are_nested(values):
            continue
        size_in_bits = entry.get("size_in_bits") is True
        subfields = _subfield_entries(entry)
        nested.append(
            GssNestedStructure(
                name=_require_text(entry.get("name"), f"fields entry {index} name"),
                fields=_nested_fields(values, size_in_bits=size_in_bits, location_prefix=f"fields entry {index} value"),
                size_in_bits=size_in_bits,
                value_tables=_read_named_tables(subfields, location_prefix=f"fields entry {index} subfield"),
                defined_names=tuple(
                    item["name"].strip()
                    for item in subfields
                    if isinstance(item, dict) and isinstance(item.get("name"), str)
                ),
            )
        )
    return tuple(nested)


def _read_defined_names(body: dict[str, object]) -> tuple[str, ...]:
    names: list[str] = []
    for entry in _read_table_list(body, "fields"):
        if isinstance(entry, dict) and isinstance(entry.get("name"), str):
            names.append(entry["name"].strip())
        if isinstance(entry, dict):
            names.extend(
                item["name"].strip()
                for item in _subfield_entries(entry)
                if isinstance(item, dict) and isinstance(item.get("name"), str)
            )
    return tuple(names)


def _read_field(value: object, index: int, *, size_in_bits: bool) -> GssField:
    if not isinstance(value, dict):
        raise GssSourceError(f"structure entry {index} must be a mapping")
    description = value.get("description", "")
    if description is None:
        description = ""
    if not isinstance(description, str):
        raise GssSourceError(f"structure entry {index} description must be text")
    return GssField(
        field=_require_text(value.get("field"), f"structure entry {index} field"),
        type_text=_require_text(value.get("type"), f"structure entry {index} type"),
        size=_raw_size(value.get("size")),
        size_in_bits=size_in_bits,
        description=description.strip(),
    )


def read_structure(body: dict[str, object], source_path: str) -> GssStructure:
    """Read identifier, name, description, and structure fields from one document body.

    Args:
        body: Mapping under ``characteristic`` or ``ad_type``.
        source_path: Repository-relative path recorded with the document.

    Returns:
        Raw structure. Field phrases are not interpreted.

    Raises:
        GssSourceError: If required text or the structure list is missing.
    """
    structure = body.get("structure")
    if not isinstance(structure, list) or not structure:
        raise GssSourceError(f"{source_path} has no structure")
    return GssStructure(
        identifier=_require_text(body.get("identifier"), "identifier"),
        name=_require_text(body.get("name"), "name"),
        description=_require_text(body.get("description"), "description"),
        fields=tuple(
            _read_field(entry, index, size_in_bits=body.get("size_in_bits") is True)
            for index, entry in enumerate(structure)
        ),
        source_path=source_path,
        value_tables=_read_value_tables(body),
        defined_names=_read_defined_names(body),
        nested_structures=_read_nested_structures(body),
    )
