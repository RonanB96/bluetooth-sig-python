"""One C enumeration for one value table.

A table's identity is its entries in order: kind, raw code, and description.
Tables with the same entries share a C name. A name that would belong to two
different tables, or to a characteristic struct, is not emitted.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from tools.gss_ir.normalise.field_name import parse_field_name
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.sources.gss import GssCharacteristic
from tools.gss_ir.v1 import IDENTIFIER_PREFIX

_VALUE_SUFFIX = "_value"

# Public tags and typedef names are part of the C namespace generated enums must not reuse.
PUBLIC_C_TYPE_NAMES = frozenset(
    {
        "btsig_bytes",
        "btsig_characteristic",
        "btsig_characteristic_descriptor",
        "btsig_concern",
        "btsig_context",
        "btsig_error",
        "btsig_field_descriptor",
        "btsig_field_row",
        "btsig_identity",
        "btsig_layout",
        "btsig_limits_spec",
        "btsig_member_ref",
        "btsig_scale_spec",
        "btsig_sentinel",
        "btsig_sentinel_meaning",
        "btsig_status",
        "btsig_table_ref",
        "btsig_tables",
        "btsig_text_ref",
        "btsig_uuid",
        "btsig_uuid16",
        "btsig_uuid128",
        "btsig_uuid_kind",
        "btsig_value_kind",
        "btsig_wire_spec",
        "btsig_wire_type",
    }
)


class EnumerationTypeError(ValueError):
    """Two different enumerations resolved to one C name."""

    def __init__(self, detail: str) -> None:
        """Initialise the error with a diagnostic detail."""
        super().__init__(detail)
        self.detail = detail


@dataclass(frozen=True, kw_only=True)
class EnumerationUse:
    """One characteristic field or value table that uses an enumeration."""

    characteristic_id: str
    table_name: str


@dataclass(frozen=True, kw_only=True)
class EnumerationType:
    """A shared or single-use enumeration and every table that matches it."""

    name: str
    uses: tuple[EnumerationUse, ...]

    @property
    def characteristics(self) -> tuple[str, ...]:
        """Characteristic identifiers that contain this table, in order.

        Returns:
            Identifiers with duplicates removed.
        """
        seen: list[str] = []
        for use in self.uses:
            if use.characteristic_id not in seen:
                seen.append(use.characteristic_id)
        return tuple(seen)


def assign_gss_enumerations(characteristics: Sequence[GssCharacteristic]) -> tuple[EnumerationType, ...]:
    """Assign one C name to each distinct GSS value table.

    Args:
        characteristics: GSS documents. A document with no value table contributes
            its struct name to the reserved set and nothing else.

    Returns:
        One type per distinct table, sorted by C name.

    Raises:
        EnumerationTypeError: If two different tables resolve to one C name.
    """
    reserved = set(PUBLIC_C_TYPE_NAMES)
    reserved.update(f"btsig_{_short(item.identifier)}" for item in characteristics)
    grouped: dict[tuple[tuple[str, str, str], ...], list[tuple[str, str, str]]] = defaultdict(list)
    for characteristic in characteristics:
        for table in characteristic.value_tables:
            if not table.entries:
                continue
            key = tuple((entry.kind, entry.raw, entry.description) for entry in table.entries)
            grouped[key].append((characteristic.identifier, table.name, _table_candidate(table.name, reserved)))
    ordered = tuple((key, tuple(uses)) for key, uses in sorted(grouped.items()))
    chosen = _choose_names(ordered, reserved)
    types = [
        EnumerationType(
            name=name,
            uses=tuple(EnumerationUse(characteristic_id=item[0], table_name=item[1]) for item in uses),
        )
        for (_key, uses), name in zip(ordered, chosen, strict=True)
    ]
    return tuple(sorted(types, key=lambda item: item.name))


def assign_enumeration_names(
    groups: Sequence[tuple[object, tuple[tuple[str, str, str], ...]]],
    reserved: set[str],
) -> dict[tuple[str, str], str]:
    """Choose a C name for each enumeration group.

    Args:
        groups: ``(key, uses)``. Each use is ``(characteristic id, field name, candidate)``.
            Uses that share a key are one enumeration.
        reserved: C struct names that an enumeration must not reuse.

    Returns:
        ``(characteristic id, field name)`` mapped to the C enumeration name.

    Raises:
        EnumerationTypeError: If two different keys resolve to one C name.
    """
    chosen = _choose_names(groups, reserved)
    assigned: dict[tuple[str, str], str] = {}
    for (_, uses), name in zip(groups, chosen, strict=True):
        for characteristic_id, field_name, _candidate in uses:
            previous = assigned.get((characteristic_id, field_name))
            if previous is not None and previous != name:
                raise EnumerationTypeError(f"{characteristic_id} field {field_name} has two enumeration names")
            assigned[(characteristic_id, field_name)] = name
    return assigned


def _choose_names(
    groups: Sequence[tuple[object, tuple[tuple[str, str, str], ...]]],
    reserved: set[str],
) -> list[str]:
    preferred = [_preferred_name(uses) for _key, uses in groups]
    counts = Counter(preferred)
    taken = set(reserved)
    chosen: list[str] = []
    for (_key, uses), name in zip(groups, preferred, strict=True):
        if counts[name] == 1 and name not in taken:
            chosen.append(name)
            taken.add(name)
            continue
        specific = _specific_name(uses)
        if specific in taken:
            raise EnumerationTypeError(f"{specific} names two enumerations")
        taken.add(specific)
        chosen.append(specific)
    return chosen


def _preferred_name(uses: tuple[tuple[str, str, str], ...]) -> str:
    return sorted({candidate for _identifier, _field, candidate in uses})[0]


def _specific_name(uses: tuple[tuple[str, str, str], ...]) -> str:
    identifier = min(characteristic_id for characteristic_id, _field, _candidate in uses)
    field_names = sorted({field for _identifier, field, _candidate in uses})
    stem = _identifier_text(field_names[0], field_names[0])
    return f"btsig_{_c_short(identifier)}_{stem}"


def _table_candidate(table_name: str, reserved: set[str]) -> str:
    stem = _identifier_text(table_name, table_name)
    name = f"btsig_{stem}"
    if name in reserved:
        return f"{name}{_VALUE_SUFFIX}"
    return name


def _identifier_text(label: str, location: str) -> str:
    parsed = parse_field_name(label)
    if isinstance(parsed, Unsupported):
        raise EnumerationTypeError(f"{location}: {parsed.detail}")
    return parsed


def _short(identifier: str) -> str:
    return identifier.removeprefix(IDENTIFIER_PREFIX)


def _c_short(identifier: str) -> str:
    return _short(identifier).replace("-", "_").replace(".", "_")
