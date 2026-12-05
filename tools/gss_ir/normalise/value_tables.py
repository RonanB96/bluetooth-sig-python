"""Index named-value tables and resolve explicit cross-document references."""

from __future__ import annotations

import re
from pathlib import Path

from tools.gss_ir.sources import GssField, GssSourceError, GssValueTable, read_characteristic

from .field_name import parse_field_name
from .result import Unsupported
from .source_paths import _GSS_DIRECTORY, _relative

_TABLE_REFERENCE = re.compile(
    r"\\autoref\{sec:(org\.bluetooth\.characteristic\.[A-Za-z0-9_.-]+)/field/([A-Za-z0-9_-]+)\}"
)


def _value_tables(tables: tuple[GssValueTable, ...]) -> dict[str, GssValueTable] | Unsupported:
    indexed: dict[str, GssValueTable] = {}
    for table in tables:
        name = parse_field_name(table.name)
        if isinstance(name, Unsupported):
            return Unsupported(rule="named_values", detail=name.detail)
        if name in indexed:
            return Unsupported(rule="named_values", detail=f"duplicate value table '{name}'")
        indexed[name] = table
    return indexed


def _defined(names: tuple[str, ...]) -> frozenset[str]:
    return frozenset(name for name in (parse_field_name(item) for item in names) if not isinstance(name, Unsupported))


def _resolve_value_table(
    raw: GssField,
    tables: dict[str, GssValueTable],
    defined: frozenset[str],
    *,
    identifier: str,
    root: Path,
) -> GssValueTable | Unsupported | None:
    """Find the value table a structure entry names.

    An explicit ``/field/`` reference selects that definition, which may sit in
    another characteristic. A definition without values is prose and yields no
    table. A reference to a name no definition carries is unsupported.
    """
    targets = set(_TABLE_REFERENCE.findall(raw.description))
    if len(targets) > 1:
        return Unsupported(rule="named_values", detail=f"{raw.field} has ambiguous table references")
    if not targets:
        name = parse_field_name(raw.field)
        return None if isinstance(name, Unsupported) else tables.get(name)
    target, slug = next(iter(targets))
    name = parse_field_name(slug)
    if isinstance(name, Unsupported):
        return Unsupported(rule="named_values", detail=name.detail)
    if target != identifier:
        path = root / _GSS_DIRECTORY / f"{target}.yaml"
        try:
            source = read_characteristic(path, source_path=_relative(path, root))
        except (GssSourceError, OSError) as error:
            return Unsupported(rule="named_values", detail=f"table target {target}: {error}")
        if source.identifier != target:
            return Unsupported(rule="named_values", detail=f"table target identifier mismatch: {target}")
        indexed = _value_tables(source.value_tables)
        if isinstance(indexed, Unsupported):
            return indexed
        tables = indexed
        defined = _defined(source.defined_names)
    table = tables.get(name)
    if table is not None:
        return table
    if name in defined:
        return None
    return Unsupported(rule="named_values", detail=f"missing value table {target}/field/{slug}")
