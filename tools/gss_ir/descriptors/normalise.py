"""Normalise retained GATT descriptor layouts into IR documents."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.normalise.assemble import _build_fields
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.source_paths import _assigned_numbers
from tools.gss_ir.normalise.value_tables import _defined, _value_tables
from tools.gss_ir.sources import GssSourceError, read_assigned_entries, read_descriptors
from tools.gss_ir.v1 import IR_VERSION, DocumentKind, IrContractError, IrDocument, Provenance, validate_ir

from .model import GattDescriptorSchema

_DESCRIPTOR_UUIDS = Path("bluetooth_sig/assigned_numbers/uuids/descriptors.yaml")


def normalise_descriptors(root: Path) -> tuple[GattDescriptorSchema, ...]:
    """Read retained GATT descriptor layouts and join assigned descriptor UUIDs.

    Args:
        root: Repository root that contains the descriptor documents and Assigned Numbers.

    Returns:
        Descriptor schemas sorted by UUID. An empty or missing source
        directory returns an empty tuple.

    Raises:
        GssSourceError: If a document is missing, duplicated, cannot be joined,
            or the descriptor layout is not supported.
        OSError: If a source file cannot be read.
    """
    rows = read_descriptors(root)
    if not rows:
        return ()
    assigned = {
        record.identifier: record
        for record in read_assigned_entries(root / _DESCRIPTOR_UUIDS, key_name="descriptor UUID")
    }
    units = _assigned_numbers(str(root.resolve()))[1]
    schemas: list[GattDescriptorSchema] = []
    for row in rows:
        record = assigned.get(row.identifier)
        if record is None:
            raise GssSourceError(f"{row.identifier} is not an assigned descriptor UUID")
        if record.uuid != row.uuid:
            raise GssSourceError(
                f"{row.identifier} UUID 0x{row.uuid:04X} does not match assigned UUID 0x{record.uuid:04X}"
            )
        if record.name != row.name:
            raise GssSourceError(f"{row.identifier} name {row.name!r} does not match assigned name {record.name!r}")
        tables = _value_tables(row.structure.value_tables)
        if isinstance(tables, Unsupported):
            raise GssSourceError(tables.detail)
        fields = _build_fields(
            row.fields,
            tables,
            root=root,
            units=units,
            stack=frozenset({row.identifier}),
            identifier=row.identifier,
            defined=_defined(row.structure.defined_names),
            nested=row.structure.nested_structures,
        )
        if isinstance(fields, Unsupported):
            raise GssSourceError(fields.detail)
        document = IrDocument(
            schema_version=IR_VERSION,
            identifier=row.identifier,
            uuid=row.uuid,
            provenance=Provenance(source_path=row.source_path, source_identifier=row.identifier),
            fields=tuple(fields),
            description=row.description,
            kind=DocumentKind.GATT_DESCRIPTOR,
        )
        try:
            validate_ir(document)
        except IrContractError as error:
            raise GssSourceError(f"{row.identifier}: {error.detail}") from error
        schemas.append(
            GattDescriptorSchema(
                identifier=row.identifier,
                name=row.name,
                uuid=row.uuid,
                document=document,
            )
        )
    return tuple(sorted(schemas, key=lambda schema: schema.uuid))
