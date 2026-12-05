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
_PRESENCE_SENTENCE = re.compile(
    r"Present if bit \d+ of (?:the )?.+? field is set to [01]\.?",
    re.IGNORECASE,
)
_SEE_WORD = re.compile(r"\bSee\b", re.IGNORECASE)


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


def unapplied_prose_table(
    raw: GssField,
    tables: dict[str, GssValueTable],
    defined: frozenset[str],
) -> Unsupported | None:
    """Reject a scalar whose only specification is a field table with no values.

    An array bound or a unit, range, or other sentence on the structure entry is
    a specification this parser can apply. A bare ``See`` link is not.

    Args:
        raw: Structure entry.
        tables: Value tables indexed by field name.
        defined: Every field-definition name, including prose-only definitions.

    Returns:
        An unsupported result when the entry points at prose and nothing else.
        ``None`` when the entry does not.
    """
    if "[" in raw.type_text or raw.type_text.startswith("boolean"):
        return None
    targets = _TABLE_REFERENCE.findall(raw.description)
    if len(targets) != 1:
        return None
    _target, slug = targets[0]
    name = parse_field_name(slug)
    if isinstance(name, Unsupported) or name in tables or name not in defined:
        return None
    leftover = _SEE_WORD.sub("", _PRESENCE_SENTENCE.sub("", _TABLE_REFERENCE.sub("", raw.description)))
    if "".join(leftover.split()).strip("."):
        return None
    target, _slug = targets[0]
    return Unsupported(rule="named_values", detail=f"field table {target}/field/{slug} has no values")
