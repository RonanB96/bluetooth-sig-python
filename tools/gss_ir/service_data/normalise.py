"""Normalise retained Service Data remainder layouts into IR documents."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.normalise.assemble import _build_fields
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.source_paths import _assigned_numbers
from tools.gss_ir.normalise.value_tables import _defined, _value_tables
from tools.gss_ir.sources import GssSourceError, read_assigned_entries, read_service_data_remainders
from tools.gss_ir.v1 import (
    IR_VERSION,
    SERVICE_DATA_PREFIX,
    DocumentKind,
    IrContractError,
    IrDocument,
    Provenance,
    validate_ir,
)

from .model import ServiceDataRemainderSchema

_SERVICE_UUIDS = Path("bluetooth_sig/assigned_numbers/uuids/service_uuids.yaml")


def _remainder_identifier(service_identifier: str) -> str:
    suffix = service_identifier.removeprefix("org.bluetooth.service.")
    return f"{SERVICE_DATA_PREFIX}{suffix}_service_data"


def normalise_service_data(root: Path) -> tuple[ServiceDataRemainderSchema, ...]:
    """Read retained Service Data remainder layouts and join assigned service UUIDs.

    Args:
        root: Repository root that contains the remainder documents and Assigned Numbers.

    Returns:
        Remainder schemas sorted by service UUID. An empty or missing source
        directory returns an empty tuple.

    Raises:
        GssSourceError: If a document is missing, duplicated, cannot be joined,
            or the remainder layout is not supported.
        OSError: If a source file cannot be read.
    """
    rows = read_service_data_remainders(root)
    if not rows:
        return ()
    services = {
        record.identifier: record for record in read_assigned_entries(root / _SERVICE_UUIDS, key_name="service UUID")
    }
    units = _assigned_numbers(str(root.resolve()))[1]
    schemas: list[ServiceDataRemainderSchema] = []
    for row in rows:
        service = services.get(row.identifier)
        if service is None:
            raise GssSourceError(f"{row.identifier} is not an assigned service UUID")
        if service.uuid != row.uuid:
            raise GssSourceError(
                f"{row.identifier} UUID 0x{row.uuid:04X} does not match assigned UUID 0x{service.uuid:04X}"
            )
        if service.name != row.name:
            raise GssSourceError(f"{row.identifier} name {row.name!r} does not match assigned name {service.name!r}")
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
        )
        if isinstance(fields, Unsupported):
            raise GssSourceError(fields.detail)
        identifier = _remainder_identifier(row.identifier)
        document = IrDocument(
            schema_version=IR_VERSION,
            identifier=identifier,
            uuid=row.uuid,
            provenance=Provenance(source_path=row.source_path, source_identifier=identifier),
            fields=tuple(fields),
            description=row.description,
            kind=DocumentKind.SERVICE_DATA_REMAINDER,
        )
        try:
            validate_ir(document)
        except IrContractError as error:
            raise GssSourceError(f"{row.identifier}: {error.detail}") from error
        schemas.append(
            ServiceDataRemainderSchema(
                identifier=row.identifier,
                name=row.name,
                uuid=row.uuid,
                document=document,
            )
        )
    return tuple(sorted(schemas, key=lambda schema: schema.uuid))
