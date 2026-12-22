"""Assemble a self-contained IR document from phrase-rule results."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from tools.gss_ir.sources import (
    STRUCT_TYPE,
    GssField,
    GssNestedStructure,
    GssSourceError,
    GssValueTable,
    read_characteristic,
)
from tools.gss_ir.v1 import (
    IR_VERSION,
    SUBBYTE_WIDTHS,
    WIRE_SIZE_BYTES,
    IrContractError,
    IrDocument,
    Presence,
    Provenance,
    ScalarField,
    Transform,
    WireType,
    are_variants,
    validate_ir,
    with_cited_format,
    with_name,
    with_presence,
)

from .arrays import array_field
from .autoref import AutorefKind, autoref_targets
from .field_builders import _attached_field, _fixed_uuid_field, _scalar, _subbyte_field, _utf8_field, _uuid_field
from .field_name import parse_field_name
from .fixed_size import parse_fixed_size, parse_total_size
from .gatt_uuid import is_gatt_uuid_type
from .inline_values import inline_table_for_wire, parse_inline_values
from .named_values import apply_named_values, closed_value_table
from .presence import optional_size, parse_presence
from .result import Unsupported
from .source_paths import (
    _GSS_DIRECTORY,
    _assigned_numbers,
    _paths_by_identifier,
    _relative,
    iter_characteristic_paths,
    repository_root,
)
from .struct_ref import (
    copied_field_name,
    copied_member_name,
    parse_nested_struct_reference,
    parse_struct_reference,
)
from .subbyte import parse_subbyte_type
from .utf8 import parse_utf8_type
from .value_tables import _defined, _resolve_value_table, _value_tables, unapplied_prose_table
from .wire_type import integer_domain, outside_wire_detail, parse_wire_type

__all__ = ["iter_characteristic_paths", "normalise_identifier", "normalise_path", "repository_root"]

CHARACTERISTIC_UUID_RULE = "characteristic_uuid"


def _layout_octets(fields: tuple[ScalarField, ...]) -> int | None:
    """Sum the wire width of whole-word scalars, or ``None`` when the layout is not fixed."""
    total = 0
    pending_bits = 0
    for field in fields:
        if field.presence is not None or field.array is not None:
            return None
        bit_width = field.bit_width or SUBBYTE_WIDTHS.get(field.wire_type, 0)
        if bit_width:
            pending_bits += bit_width
            continue
        if pending_bits:
            if pending_bits % 8:
                return None
            total += pending_bits // 8
            pending_bits = 0
        width = WIRE_SIZE_BYTES.get(field.wire_type)
        if width is None:
            return None
        total += width
    if pending_bits:
        if pending_bits % 8:
            return None
        total += pending_bits // 8
    return total or None


def _unresolved_reference(referenced: str) -> Unsupported:
    return Unsupported(rule="struct_ref", detail=f"{referenced} does not resolve to one integer scalar")


def _characteristic_yaml(root: Path, referenced: str) -> Path | None:
    path = root / _GSS_DIRECTORY / f"{referenced}.yaml"
    if path.is_file():
        return path
    indexed = _paths_by_identifier(str(root.resolve())).get(referenced)
    if indexed is None:
        return None
    path = Path(indexed)
    return path if path.is_file() else None


def _copy_scalar(raw: GssField, referenced: str, copied: ScalarField) -> tuple[ScalarField, ...] | Unsupported:
    sized = parse_fixed_size(raw.size, copied.wire_type)
    if isinstance(sized, Unsupported):
        return sized
    name = copied_field_name(raw.field, referenced)
    if isinstance(name, Unsupported):
        return name
    return (
        ScalarField(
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
            uuid_kind=copied.uuid_kind,
        ),
    )


def _copy_layout(
    raw: GssField,
    referenced: str,
    fields: tuple[ScalarField, ...],
) -> tuple[ScalarField, ...] | Unsupported:
    octets = _layout_octets(fields)
    if octets is None:
        return _unresolved_reference(referenced)
    agreed = parse_total_size(raw.size, octets)
    if isinstance(agreed, Unsupported):
        return agreed
    copied_fields: list[ScalarField] = []
    for copied in fields:
        name = copied_member_name(raw.field, copied.name)
        if isinstance(name, Unsupported):
            return name
        copied_fields.append(with_name(copied, name))
    return tuple(copied_fields)


def _nested_index(
    nested: tuple[GssNestedStructure, ...],
) -> dict[str, GssNestedStructure] | Unsupported:
    indexed: dict[str, GssNestedStructure] = {}
    for item in nested:
        name = parse_field_name(item.name)
        if isinstance(name, Unsupported):
            return Unsupported(rule="struct_ref", detail=name.detail)
        if name in indexed:
            return Unsupported(rule="struct_ref", detail=f"duplicate nested structure '{name}'")
        indexed[name] = item
    return indexed


def _expand_nested_structure(
    raw: GssField,
    nested: GssNestedStructure,
    *,
    root: Path,
    units: dict[str, int],
    stack: frozenset[str],
    identifier: str,
    tables: dict[str, GssValueTable],
    defined: frozenset[str],
    nested_structures: tuple[GssNestedStructure, ...],
) -> tuple[ScalarField, ...] | Unsupported:
    merged = dict(tables)
    extra = _value_tables(nested.value_tables)
    if isinstance(extra, Unsupported):
        return extra
    merged.update(extra)
    built = _build_fields(
        nested.fields,
        merged,
        root=root,
        units=units,
        stack=stack,
        identifier=identifier,
        defined=defined | _defined(nested.defined_names),
        nested=nested_structures,
    )
    if isinstance(built, Unsupported):
        return built
    octets = _layout_octets(built)
    if octets is None:
        return Unsupported(rule="struct_ref", detail=f"{nested.name} does not resolve to a fixed layout")
    agreed = parse_total_size(raw.size, octets)
    if isinstance(agreed, Unsupported):
        return agreed
    copied: list[ScalarField] = []
    for field in built:
        name = copied_member_name(raw.field, field.name)
        if isinstance(name, Unsupported):
            return name
        copied.append(with_name(field, name))
    return tuple(copied)


def _struct_field(
    raw: GssField,
    *,
    root: Path,
    units: dict[str, int],
    stack: frozenset[str],
    identifier: str,
    tables: dict[str, GssValueTable],
    defined: frozenset[str],
    nested: tuple[GssNestedStructure, ...],
) -> tuple[ScalarField, ...] | Unsupported:
    referenced = parse_struct_reference(raw.description)
    if isinstance(referenced, Unsupported):
        slug = parse_nested_struct_reference(raw.description, identifier)
        if slug is None:
            return referenced
        indexed = _nested_index(nested)
        if isinstance(indexed, Unsupported):
            return indexed
        nested_name = parse_field_name(slug)
        layout = None if isinstance(nested_name, Unsupported) else indexed.get(nested_name)
        if layout is None:
            return referenced
        return _expand_nested_structure(
            raw,
            layout,
            root=root,
            units=units,
            stack=stack,
            identifier=identifier,
            tables=tables,
            defined=defined,
            nested_structures=nested,
        )
    if referenced in stack:
        return Unsupported(rule="struct_ref", detail=f"cycle at {referenced}")
    path = _characteristic_yaml(root, referenced)
    if path is None:
        return _unresolved_reference(referenced)
    resolved = normalise_path(path, root=root, stack=stack)
    if isinstance(resolved, Unsupported) or not resolved.fields:
        return _unresolved_reference(referenced)
    if len(resolved.fields) == 1:
        return _copy_scalar(raw, referenced, resolved.fields[0])
    return _copy_layout(raw, referenced, resolved.fields)


def _require_wire_fit(field: ScalarField) -> ScalarField | Unsupported:
    span = integer_domain(field.wire_type)
    if span is None:
        return field
    low, high = span
    if field.minimum < low or field.maximum > high:
        return Unsupported(rule="range", detail=outside_wire_detail(field.wire_type))
    return field


def _one_field(
    raw: GssField,
    *,
    root: Path,
    units: dict[str, int],
    stack: frozenset[str],
    identifier: str,
    tables: dict[str, GssValueTable],
    defined: frozenset[str],
    nested: tuple[GssNestedStructure, ...],
    absent_domain: tuple[int, int] | None = None,
) -> ScalarField | tuple[ScalarField, ...] | Unsupported:
    if raw.type_text == STRUCT_TYPE:
        return _struct_field(
            raw,
            root=root,
            units=units,
            stack=stack,
            identifier=identifier,
            tables=tables,
            defined=defined,
            nested=nested,
        )
    array = array_field(raw, units)
    if array is not None:
        return array
    fixed_uuid = _fixed_uuid_field(raw, units)
    if fixed_uuid is not None:
        return fixed_uuid
    if is_gatt_uuid_type(raw.type_text):
        return _uuid_field(raw)
    utf8 = parse_utf8_type(raw.type_text)
    if utf8 is not None:
        return _utf8_field(raw, utf8, units)
    attached = _attached_field(raw)
    if attached is not None:
        return attached
    subbyte = parse_subbyte_type(raw.type_text)
    if subbyte is not None:
        return _subbyte_field(raw, subbyte, units)
    return _scalar(raw, units, absent_domain=absent_domain)


def _format_constraints(field: ScalarField) -> tuple[object, ...]:
    """Value constraints a cited characteristic must contribute. Name and presence stay local."""
    return (
        field.wire_type,
        field.minimum,
        field.maximum,
        field.transform,
        field.unit,
        field.sentinels,
        field.enumerators,
        field.value_set,
        field.bit_offset,
        field.bit_width,
        field.array,
        field.utf8_capacity,
        field.uuid_kind,
    )


def _apply_cited_format(built: ScalarField, cited: ScalarField) -> ScalarField:
    """Copy cited value constraints. Name, description and presence stay local."""
    return with_cited_format(built, cited)


def _require_cited_format(
    raw: GssField,
    built: ScalarField,
    *,
    root: Path,
    stack: frozenset[str],
    identifier: str,
) -> ScalarField | Unsupported:
    """Apply the format of a cited characteristic scalar, then require that it matches."""
    cited = list(
        dict.fromkeys(
            target.identifier
            for target in autoref_targets(raw.description)
            if target.kind is AutorefKind.CHARACTERISTIC and target.identifier is not None
        )
    )
    if not cited:
        return built
    if len(cited) != 1:
        return Unsupported(rule="format_ref", detail="format reference names more than one characteristic")
    referenced = cited[0]
    if referenced in stack:
        return Unsupported(rule="format_ref", detail=f"cycle at {referenced}")
    path = _characteristic_yaml(root, referenced)
    if path is None:
        return Unsupported(rule="format_ref", detail=f"{referenced} does not resolve to one scalar")
    resolved = normalise_path(path, root=root, stack=stack | {identifier})
    if isinstance(resolved, Unsupported):
        return Unsupported(rule="format_ref", detail=f"{referenced} {resolved.rule}: {resolved.detail}")
    if len(resolved.fields) != 1:
        return Unsupported(rule="format_ref", detail=f"{referenced} does not resolve to one scalar")
    cited_field = resolved.fields[0]
    if built.wire_type != cited_field.wire_type:
        return Unsupported(rule="format_ref", detail=f"{referenced} format was not applied")
    applied = _apply_cited_format(built, cited_field)
    if _format_constraints(applied) != _format_constraints(cited_field):
        return Unsupported(rule="format_ref", detail=f"{referenced} format was not applied")
    return applied


def _field_variants(
    raw: GssField,
    tables: dict[str, GssValueTable],
    *,
    root: Path,
    units: dict[str, int],
    stack: frozenset[str],
    identifier: str,
    defined: frozenset[str],
    nested: tuple[GssNestedStructure, ...] = (),
) -> tuple[ScalarField, ...] | Unsupported:
    """Build one structure entry plus the reserved or slice members its table adds."""
    table = _resolve_value_table(raw, tables, defined, identifier=identifier, root=root)
    if isinstance(table, Unsupported):
        return table
    if table is None:
        table = parse_inline_values(raw.field, raw.description)
        if table is not None:
            table = inline_table_for_wire(table, parse_wire_type(raw.type_text))
    absent_domain = None
    if table is not None and closed_value_table(table):
        wire = parse_wire_type(raw.type_text)
        if not isinstance(wire, Unsupported):
            absent_domain = integer_domain(wire)
    built = _one_field(
        raw,
        root=root,
        units=units,
        stack=stack,
        identifier=identifier,
        tables=tables,
        defined=defined,
        nested=nested,
        absent_domain=absent_domain,
    )
    if isinstance(built, Unsupported):
        return built
    if isinstance(built, tuple):
        return built
    if table is None:
        return (built,)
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
    if "[" in raw.type_text and raw.type_text.startswith(("uint", "sint")):
        return raw, gate
    width = optional_size(raw.size)
    if width is None:
        return Unsupported(rule="presence", detail=f"size {raw.size!r} is not '0 or N' for a gated field")
    if width == "n":
        return replace(raw, size="n"), gate
    return replace(raw, size=width), gate


def _gated_members(
    raw: GssField, expanded: tuple[ScalarField, ...], gate: Presence
) -> tuple[ScalarField, ...] | Unsupported:
    """Attach one presence gate to every member of a gated field.

    A copied Date Time layout is several whole-word members. A packed flags word is
    one parent plus its slices. Both keep one presence gate on every member.
    """
    whole = all(item.bit_width == 0 and item.array is None for item in expanded)
    packed = (
        len(expanded) > 1
        and expanded[0].bit_width == 0
        and expanded[0].array is None
        and all(item.bit_width != 0 and item.array is None for item in expanded[1:])
    )
    if len(expanded) != 1 and not whole and not packed:
        return Unsupported(rule="presence", detail=f"{raw.field} expands to more than one member")
    if any(item.wire_type in SUBBYTE_WIDTHS for item in expanded):
        return Unsupported(rule="presence", detail="a sub-byte field cannot be gated")
    return tuple(with_presence(item, gate) for item in expanded)


def _build_fields(
    raw_fields: tuple[GssField, ...],
    tables: dict[str, GssValueTable],
    *,
    root: Path,
    units: dict[str, int],
    stack: frozenset[str],
    identifier: str,
    defined: frozenset[str],
    nested: tuple[GssNestedStructure, ...] = (),
) -> tuple[ScalarField, ...] | Unsupported:
    """Build IR scalar fields from GSS field rows and resolved value tables.

    Args:
        raw_fields: Ordered GSS field rows from the source document.
        tables: Named value tables cited by those fields.
        root: Repository root used to resolve referenced characteristics.
        units: Assigned unit identifier to UUID map.
        stack: Characteristic identifiers already on the struct-ref path.
        identifier: Document identifier used in diagnostics.
        defined: Local names defined by this document's value tables.

    Returns:
        Ordered scalar fields, or the first unsupported rule.
    """
    fields: list[ScalarField] = []
    gaps: list[Unsupported] = []
    leader = parse_field_name(raw_fields[0].field)
    leader_name = "" if isinstance(leader, Unsupported) else leader
    for position, entry in enumerate(raw_fields):
        gated = _gated_raw(entry, leader_name, position)
        if isinstance(gated, Unsupported):
            return gated
        raw, gate = gated
        expanded = _field_variants(
            raw,
            tables,
            root=root,
            units=units,
            stack=stack,
            identifier=identifier,
            defined=defined,
            nested=nested,
        )
        if isinstance(expanded, Unsupported):
            return expanded
        if len(expanded) == 1 and raw.type_text != STRUCT_TYPE:
            prose = unapplied_prose_table(entry, tables, defined)
            if prose is not None:
                gaps.append(prose)
            cited = _require_cited_format(entry, expanded[0], root=root, stack=stack, identifier=identifier)
            if isinstance(cited, Unsupported):
                gaps.append(cited)
            else:
                expanded = (cited,)
        if gate is not None:
            gated_members = _gated_members(raw, expanded, gate)
            if isinstance(gated_members, Unsupported):
                return gated_members
            expanded = gated_members
        for item in expanded:
            if item.array and item.array.count_prefixed:
                prefix = raw_fields[position - 1].field if position else ""
                if prefix != "Count" and (
                    not prefix.endswith(" Count") or f"Count is the {prefix}." not in raw.description
                ):
                    return Unsupported(rule="array", detail=f"{raw.field}: unresolved Count prefix")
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
    uuid_indexes = [index for index, field in enumerate(fields) if field.wire_type is WireType.GATT_UUID]
    if uuid_indexes and uuid_indexes != [len(fields) - 1]:
        return Unsupported(rule="gatt_uuid", detail="gatt_uuid must be the last field")
    return gaps[0] if gaps else tuple(fields)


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
        nested=characteristic.nested_structures,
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
