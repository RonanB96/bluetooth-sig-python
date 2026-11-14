"""Assemble a self-contained IR document from phrase-rule results."""

from __future__ import annotations

import re
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from tools.gss_ir.sources import (
    STRUCT_TYPE,
    GssField,
    GssSourceError,
    GssValueTable,
    read_characteristic,
    read_characteristic_uuids,
    read_unit_uuids,
)
from tools.gss_ir.v1 import (
    IR_VERSION,
    IrContractError,
    IrDocument,
    Presence,
    Provenance,
    ScalarField,
    Transform,
    WireType,
    are_variants,
    validate_ir,
    with_presence,
)

from .field_name import parse_field_name
from .fixed_size import parse_fixed_size
from .gatt_uuid import is_gatt_uuid_type, parse_gatt_uuid_size
from .named_values import apply_named_values, closed_value_table
from .presence import optional_size, parse_presence
from .prohibited import parse_prohibited
from .result import Unsupported
from .sentinel import parse_sentinels
from .struct_ref import copied_field_name, parse_struct_reference
from .subbyte import parse_subbyte_size, parse_subbyte_type, subbyte_domain
from .transform import parse_transform
from .unit import parse_unit
from .utf8 import Utf8Type, parse_utf8_size, parse_utf8_type
from .value_range import parse_range
from .wire_type import implicit_raw_domain, integer_domain, outside_wire_detail, parse_wire_type

CHARACTERISTIC_UUID_RULE = "characteristic_uuid"
_GSS_DIRECTORY = Path("bluetooth_sig/gss")
# Characteristic documents for identifiers the SIG GSS repository lacks, or that need replacing.
_SUPPLEMENT_DIRECTORY = Path("tools/gss_ir/gss_supplement")
_CHARACTERISTIC_UUIDS = Path("bluetooth_sig/assigned_numbers/uuids/characteristic_uuids.yaml")
_UNIT_UUIDS = Path("bluetooth_sig/assigned_numbers/uuids/units.yaml")
_TABLE_REFERENCE = re.compile(
    r"\\autoref\{sec:(org\.bluetooth\.characteristic\.[A-Za-z0-9_.-]+)/field/([A-Za-z0-9_-]+)\}"
)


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


def _factors(transform: Transform | None) -> tuple[int, int, int]:
    if transform is None:
        return (1, 0, 0)
    return (transform.coefficient, transform.decimal_exponent, transform.binary_exponent)


def _uuid_field(raw: GssField) -> ScalarField | Unsupported:
    name = parse_field_name(raw.field)
    if isinstance(name, Unsupported):
        return name
    unsupported = parse_gatt_uuid_size(raw.size)
    if unsupported is not None:
        return unsupported
    return ScalarField(
        name=name,
        wire_type=WireType.GATT_UUID,
        minimum=0,
        maximum=0,
        description=raw.description,
    )


def _utf8_field(raw: GssField, utf8: Utf8Type, units: dict[str, int]) -> ScalarField | Unsupported:
    name = parse_field_name(raw.field)
    if isinstance(name, Unsupported):
        return name
    sized = parse_utf8_size(raw.size, utf8.capacity)
    if isinstance(sized, Unsupported):
        return sized
    transform = parse_transform(raw.description)
    if isinstance(transform, Unsupported):
        return transform
    if transform is not None:
        return Unsupported(rule="utf8", detail="utf8 field has a transform")
    unit = parse_unit(raw.description, units)
    if isinstance(unit, Unsupported):
        return unit
    sentinels = parse_sentinels(raw.description, WireType.UTF8)
    if isinstance(sentinels, Unsupported):
        return sentinels
    prohibited = parse_prohibited(raw.description)
    if isinstance(prohibited, Unsupported):
        return prohibited
    return ScalarField(
        name=name,
        wire_type=WireType.UTF8,
        minimum=0,
        maximum=0,
        description=raw.description,
        unit=unit,
        sentinels=sentinels,
        utf8_capacity=sized,
    )


def _subbyte_field(raw: GssField, wire: WireType, units: dict[str, int]) -> ScalarField | Unsupported:
    name = parse_field_name(raw.field)
    if isinstance(name, Unsupported):
        return name
    sized = parse_subbyte_size(raw.size, wire)
    if isinstance(sized, Unsupported):
        return sized
    transform = parse_transform(raw.description)
    if isinstance(transform, Unsupported):
        return transform
    coefficient, decimal_exponent, binary_exponent = _factors(transform)
    if coefficient == 0:
        return Unsupported(rule="transform", detail="coefficient must not be zero")
    unit = parse_unit(raw.description, units)
    if isinstance(unit, Unsupported):
        return unit
    endpoints = parse_range(
        raw.description,
        coefficient=coefficient,
        decimal_exponent=decimal_exponent,
        binary_exponent=binary_exponent,
    )
    if isinstance(endpoints, Unsupported) and endpoints.detail == "range is absent":
        endpoints = subbyte_domain(wire)
    if isinstance(endpoints, Unsupported):
        return endpoints
    sentinels = parse_sentinels(raw.description, wire)
    if isinstance(sentinels, Unsupported):
        return sentinels
    prohibited = parse_prohibited(raw.description)
    if isinstance(prohibited, Unsupported):
        return prohibited
    minimum, maximum = endpoints
    return ScalarField(
        name=name,
        wire_type=wire,
        minimum=minimum,
        maximum=maximum,
        description=raw.description,
        transform=transform,
        unit=unit,
        sentinels=sentinels,
    )


def _scalar(
    raw: GssField,
    units: dict[str, int],
    *,
    absent_domain: tuple[int, int] | None = None,
) -> ScalarField | Unsupported:
    name = parse_field_name(raw.field)
    if isinstance(name, Unsupported):
        return name
    wire = parse_wire_type(raw.type_text)
    if isinstance(wire, Unsupported):
        return wire
    sized = parse_fixed_size(raw.size, wire)
    if isinstance(sized, Unsupported):
        return sized
    transform = parse_transform(raw.description)
    if isinstance(transform, Unsupported):
        return transform
    coefficient, decimal_exponent, binary_exponent = _factors(transform)
    if coefficient == 0:
        return Unsupported(rule="transform", detail="coefficient must not be zero")
    unit = parse_unit(raw.description, units)
    if isinstance(unit, Unsupported):
        return unit
    endpoints = parse_range(
        raw.description,
        coefficient=coefficient,
        decimal_exponent=decimal_exponent,
        binary_exponent=binary_exponent,
    )
    if isinstance(endpoints, Unsupported) and endpoints.detail == "range is absent":
        domain = implicit_raw_domain(wire)
        if domain is None:
            domain = absent_domain
        if domain is None:
            # No stated range means no check beyond what the wire type can hold.
            domain = integer_domain(wire)
        if domain is not None:
            endpoints = domain
    if isinstance(endpoints, Unsupported):
        return endpoints
    sentinels = parse_sentinels(raw.description, wire)
    if isinstance(sentinels, Unsupported):
        return sentinels
    prohibited = parse_prohibited(raw.description)
    if isinstance(prohibited, Unsupported):
        return prohibited
    minimum, maximum = endpoints
    return ScalarField(
        name=name,
        wire_type=wire,
        minimum=minimum,
        maximum=maximum,
        description=raw.description,
        transform=transform,
        unit=unit,
        sentinels=sentinels,
    )


def _struct_field(
    raw: GssField,
    *,
    root: Path,
    stack: frozenset[str],
) -> ScalarField | Unsupported:
    referenced = parse_struct_reference(raw.description)
    if isinstance(referenced, Unsupported):
        return referenced
    if referenced in stack:
        return Unsupported(rule="struct_ref", detail=f"cycle at {referenced}")
    path = root / _GSS_DIRECTORY / f"{referenced}.yaml"
    if not path.is_file():
        return Unsupported(rule="struct_ref", detail=f"{referenced} does not resolve to one integer scalar")
    resolved = normalise_path(path, root=root, stack=stack)
    if isinstance(resolved, Unsupported) or len(resolved.fields) != 1:
        return Unsupported(rule="struct_ref", detail=f"{referenced} does not resolve to one integer scalar")
    copied = resolved.fields[0]
    sized = parse_fixed_size(raw.size, copied.wire_type)
    if isinstance(sized, Unsupported):
        return sized
    name = copied_field_name(raw.field, referenced)
    if isinstance(name, Unsupported):
        return name
    return ScalarField(
        name=name,
        wire_type=copied.wire_type,
        minimum=copied.minimum,
        maximum=copied.maximum,
        description=raw.description,
        transform=copied.transform,
        unit=copied.unit,
        sentinels=copied.sentinels,
        utf8_capacity=copied.utf8_capacity,
        enumerators=copied.enumerators,
        value_set=copied.value_set,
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


def _require_wire_fit(field: ScalarField) -> ScalarField | Unsupported:
    span = integer_domain(field.wire_type)
    if span is None:
        return field
    low, high = span
    if field.minimum < low or field.maximum > high:
        return Unsupported(rule="range", detail=outside_wire_detail(field.wire_type))
    return field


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


def _one_field(
    raw: GssField,
    *,
    root: Path,
    units: dict[str, int],
    stack: frozenset[str],
    absent_domain: tuple[int, int] | None = None,
) -> ScalarField | Unsupported:
    if raw.type_text == STRUCT_TYPE:
        return _struct_field(raw, root=root, stack=stack)
    if is_gatt_uuid_type(raw.type_text):
        return _uuid_field(raw)
    utf8 = parse_utf8_type(raw.type_text)
    if utf8 is not None:
        return _utf8_field(raw, utf8, units)
    subbyte = parse_subbyte_type(raw.type_text)
    if subbyte is not None:
        return _subbyte_field(raw, subbyte, units)
    return _scalar(raw, units, absent_domain=absent_domain)


def _field_variants(
    raw: GssField,
    tables: dict[str, GssValueTable],
    *,
    root: Path,
    units: dict[str, int],
    stack: frozenset[str],
    identifier: str,
    defined: frozenset[str],
) -> tuple[ScalarField, ...] | Unsupported:
    """Build one structure entry plus the reserved or slice members its table adds."""
    table = _resolve_value_table(raw, tables, defined, identifier=identifier, root=root)
    if isinstance(table, Unsupported):
        return table
    absent_domain = None
    if table is not None and closed_value_table(table):
        wire = parse_wire_type(raw.type_text)
        if not isinstance(wire, Unsupported):
            absent_domain = integer_domain(wire)
    built = _one_field(raw, root=root, units=units, stack=stack, absent_domain=absent_domain)
    if isinstance(built, Unsupported) or table is None:
        return built if isinstance(built, Unsupported) else (built,)
    named = apply_named_values(built, table)
    if isinstance(named, Unsupported):
        return named
    return named if isinstance(named, tuple) else (named,)


_REAL_WIRE = frozenset({WireType.MEDFLOAT16, WireType.MEDFLOAT32, WireType.FLOAT32})


def _member_family(field: ScalarField) -> str:
    """The kind of C member a field is stored in; two variants share one member only within a family."""
    if field.wire_type in _REAL_WIRE or (field.transform is not None and field.transform != Transform()):
        return "real"
    return "signed" if field.wire_type.value.startswith("sint") else "unsigned"


def _gated_raw(raw: GssField, leader_name: str, position: int) -> tuple[GssField, Presence | None] | Unsupported:
    """Split a gated entry into its plain-sized field and the presence rule."""
    gate = parse_presence(raw.description, leader_name)
    if gate is None or isinstance(gate, Unsupported):
        return gate if isinstance(gate, Unsupported) else (raw, None)
    if position == 0:
        return Unsupported(rule="presence", detail="the leading field cannot be optional")
    width = optional_size(raw.size)
    if width is None:
        return Unsupported(rule="presence", detail=f"size {raw.size!r} is not '0 or N' for a gated field")
    return replace(raw, size=width), gate


def _build_fields(
    raw_fields: tuple[GssField, ...],
    tables: dict[str, GssValueTable],
    *,
    root: Path,
    units: dict[str, int],
    stack: frozenset[str],
    identifier: str,
    defined: frozenset[str],
) -> tuple[ScalarField, ...] | Unsupported:
    fields: list[ScalarField] = []
    leader = parse_field_name(raw_fields[0].field)
    leader_name = "" if isinstance(leader, Unsupported) else leader
    for position, entry in enumerate(raw_fields):
        gated = _gated_raw(entry, leader_name, position)
        if isinstance(gated, Unsupported):
            return gated
        raw, gate = gated
        expanded = _field_variants(
            raw, tables, root=root, units=units, stack=stack, identifier=identifier, defined=defined
        )
        if isinstance(expanded, Unsupported):
            return expanded
        if gate is not None:
            if len(expanded) != 1:
                return Unsupported(rule="presence", detail=f"{raw.field} expands to more than one member")
            expanded = (with_presence(expanded[0], gate),)
        for item in expanded:
            fitted = _require_wire_fit(item)
            if isinstance(fitted, Unsupported):
                return fitted
            earlier = next((existing for existing in fields if existing.name == fitted.name), None)
            if earlier is not None:
                if not are_variants(earlier, fitted) or sum(item.name == fitted.name for item in fields) > 1:
                    return Unsupported(rule="field_name", detail=f"duplicate field name '{fitted.name}'")
                if _member_family(earlier) != _member_family(fitted):
                    return Unsupported(rule="presence", detail=f"variants of '{fitted.name}' differ in member type")
            fields.append(fitted)
    if any(field.wire_type is WireType.UTF8 for field in fields) and len(fields) != 1:
        return Unsupported(rule="utf8", detail="utf8 length is the whole value")
    if any(field.wire_type is WireType.GATT_UUID for field in fields) and len(fields) != 1:
        return Unsupported(rule="gatt_uuid", detail="gatt_uuid length is the whole value")
    return tuple(fields)


def normalise_path(
    path: Path,
    *,
    root: Path | None = None,
    stack: frozenset[str] = frozenset(),
) -> IrDocument | Unsupported:
    """Normalise one characteristic YAML file.

    Args:
        path: Characteristic YAML path.
        root: Repository root. Defaults to the root that contains this file.
        stack: Identifiers currently being resolved, used to stop a cycle.

    Returns:
        A validated IR document, or the first unsupported rule.
    """
    repo = repository_root() if root is None else root
    source_path = _relative(path, repo)
    try:
        characteristic = read_characteristic(path, source_path=source_path)
    except GssSourceError as error:
        return Unsupported(rule="gss_reader", detail=error.detail)
    except OSError as error:
        return Unsupported(rule="gss_reader", detail=str(error))
    if characteristic.identifier in stack:
        return Unsupported(rule="struct_ref", detail=f"cycle at {characteristic.identifier}")
    characteristic_uuids, units = _assigned_numbers(str(repo.resolve()))
    uuid = characteristic_uuids.get(characteristic.identifier)
    if uuid is None:
        return Unsupported(
            rule=CHARACTERISTIC_UUID_RULE,
            detail=f"missing UUID for {characteristic.identifier}",
        )
    tables = _value_tables(characteristic.value_tables)
    if isinstance(tables, Unsupported):
        return tables
    fields = _build_fields(
        characteristic.fields,
        tables,
        root=repo,
        units=units,
        stack=stack | {characteristic.identifier},
        identifier=characteristic.identifier,
        defined=_defined(characteristic.defined_names),
    )
    if isinstance(fields, Unsupported):
        return fields
    document = IrDocument(
        schema_version=IR_VERSION,
        identifier=characteristic.identifier,
        uuid=uuid,
        provenance=Provenance(source_path=source_path, source_identifier=characteristic.identifier),
        fields=tuple(fields),
        description=characteristic.description,
    )
    try:
        validate_ir(document)
    except IrContractError as error:
        return Unsupported(rule="ir", detail=error.detail)
    return document


def normalise_identifier(identifier: str, *, root: Path | None = None) -> IrDocument | Unsupported:
    """Normalise one characteristic by its SIG identifier.

    Args:
        identifier: ``org.bluetooth.characteristic.*`` identifier.
        root: Repository root.

    Returns:
        A validated IR document, or the first unsupported rule.
    """
    repo = repository_root() if root is None else root
    path = repo / _GSS_DIRECTORY / f"{identifier}.yaml"
    if not path.is_file():
        indexed = _paths_by_identifier(str(repo.resolve())).get(identifier)
        if indexed is None:
            return Unsupported(rule="gss_reader", detail=f"missing {identifier}")
        path = Path(indexed)
    return normalise_path(path, root=repo)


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
