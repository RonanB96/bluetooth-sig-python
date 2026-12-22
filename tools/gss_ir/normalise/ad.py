"""Normalise advertising-data YAML into IR documents."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.sources import GssSourceError, read_ad_type, read_ad_types
from tools.gss_ir.v1 import (
    AD_TYPE_PREFIX,
    IR_VERSION,
    WIRE_SIZE_BYTES,
    ArraySpec,
    DocumentKind,
    IrContractError,
    IrDocument,
    Provenance,
    ScalarField,
    WireType,
    validate_ir,
    with_array,
)

from .assemble import _build_fields
from .result import Unsupported
from .source_paths import _assigned_numbers, _relative, repository_root
from .value_tables import _defined, _value_tables

AD_TYPE_ASSIGNED_RULE = "ad_type_assigned"
AD_VALUE_MAX_OCTETS = 254

_AD_DIRECTORY = Path("tools/gss_ir/ad_supplement")
_AD_PROFILE_DIRECTORY = Path("tools/gss_ir/ad_profile_supplement")

_AD_TYPES = Path("bluetooth_sig/assigned_numbers/core/ad_types.yaml")


def iter_ad_type_paths(root: Path | None = None) -> tuple[Path, ...]:
    """Return advertising-data YAML paths in path order.

    Args:
        root: Repository root.

    Returns:
        Sorted paths of ``org.bluetooth.ad_type.*.yaml`` under ``tools/gss_ir/ad_supplement``
        and ``tools/gss_ir/ad_profile_supplement``. A missing directory is ignored.
    """
    repo = repository_root() if root is None else root
    paths = [
        *(repo / _AD_DIRECTORY).glob("org.bluetooth.ad_type.*.yaml"),
        *(repo / _AD_PROFILE_DIRECTORY).glob("org.bluetooth.ad_type.*.yaml"),
    ]
    return tuple(sorted(paths))


def _limit_ad_arrays(fields: tuple[ScalarField, ...]) -> tuple[ScalarField, ...] | Unsupported:
    fixed_octets = sum(
        WIRE_SIZE_BYTES.get(field.wire_type, 0) for field in fields if field.array is None and field.bit_width == 0
    )
    limited: list[ScalarField] = []
    for field in fields:
        array = field.array
        if array is None:
            limited.append(field)
            continue
        remaining = AD_VALUE_MAX_OCTETS - fixed_octets
        capacity = remaining // WIRE_SIZE_BYTES[field.wire_type]
        if capacity < array.minimum:
            return Unsupported(rule="array", detail=f"{field.name}: AD value leaves no valid array capacity")
        limited.append(
            with_array(
                field,
                ArraySpec(
                    minimum=array.minimum,
                    capacity=min(array.capacity, capacity),
                    count_prefixed=array.count_prefixed,
                ),
            )
        )
    return tuple(limited)


def _limit_ad_utf8(fields: tuple[ScalarField, ...]) -> tuple[ScalarField, ...]:
    return tuple(
        ScalarField(
            name=field.name,
            wire_type=field.wire_type,
            minimum=field.minimum,
            maximum=field.maximum,
            description=field.description,
            transform=field.transform,
            unit=field.unit,
            sentinels=field.sentinels,
            utf8_capacity=AD_VALUE_MAX_OCTETS,
            enumerators=field.enumerators,
            value_set=field.value_set,
            uuid_kind=field.uuid_kind,
            bit_offset=field.bit_offset,
            bit_width=field.bit_width,
            presence=field.presence,
            array=field.array,
        )
        if field.wire_type is WireType.UTF8
        and (field.utf8_capacity is None or field.utf8_capacity > AD_VALUE_MAX_OCTETS)
        else field
        for field in fields
    )


def normalise_ad_path(path: Path, *, root: Path | None = None) -> IrDocument | Unsupported:
    """Normalise one advertising-data YAML file.

    Args:
        path: Advertising-data YAML path.
        root: Repository root. Defaults to the root that contains this file.

    Returns:
        A validated IR document whose identity is the AD type value, or the first unsupported rule.
    """
    repo = repository_root() if root is None else root
    source_path = _relative(path, repo)
    try:
        ad_type = read_ad_type(path, source_path=source_path)
        assigned = read_ad_types(repo / _AD_TYPES)
    except GssSourceError as error:
        return Unsupported(rule="gss_reader", detail=error.detail)
    except OSError as error:
        return Unsupported(rule="gss_reader", detail=str(error))
    records = assigned.get(ad_type.value)
    if records is None:
        return Unsupported(
            rule=AD_TYPE_ASSIGNED_RULE,
            detail=f"AD type value 0x{ad_type.value:02X} is not assigned",
        )
    if ad_type.name not in {record.name for record in records}:
        assigned_names = ", ".join(repr(record.name) for record in records)
        return Unsupported(
            rule=AD_TYPE_ASSIGNED_RULE,
            detail=f"AD type name {ad_type.name!r} does not match assigned name {assigned_names}",
        )
    if not ad_type.identifier.startswith(AD_TYPE_PREFIX):
        return Unsupported(rule="ir", detail="identifier must use the Bluetooth SIG AD type prefix")
    units = _assigned_numbers(str(repo.resolve()))[1]
    tables = _value_tables(ad_type.value_tables)
    if isinstance(tables, Unsupported):
        return tables
    fields = _build_fields(
        ad_type.fields,
        tables,
        root=repo,
        units=units,
        stack=frozenset({ad_type.identifier}),
        identifier=ad_type.identifier,
        defined=_defined(ad_type.defined_names),
    )
    if isinstance(fields, Unsupported):
        return fields
    fields = _limit_ad_arrays(fields)
    if isinstance(fields, Unsupported):
        return fields
    fields = _limit_ad_utf8(fields)
    document = IrDocument(
        schema_version=IR_VERSION,
        identifier=ad_type.identifier,
        provenance=Provenance(source_path=source_path, source_identifier=ad_type.identifier),
        fields=tuple(fields),
        description=ad_type.description,
        kind=DocumentKind.AD_TYPE,
        ad_type=ad_type.value,
    )
    try:
        validate_ir(document)
    except IrContractError as error:
        return Unsupported(rule="ir", detail=error.detail)
    return document
