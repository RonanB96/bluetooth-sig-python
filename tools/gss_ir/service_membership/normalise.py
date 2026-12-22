"""Normalise assigned service UUIDs and permitted-characteristic membership."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.sources import (
    GssSourceError,
    battery_service_table_path,
    iter_permitted_characteristics_paths,
    read_assigned_entries,
    read_battery_service_table_3_1_names,
    read_characteristic_records,
    read_permitted_characteristics,
)
from tools.gss_ir.sources.assigned_number import AssignedUuid

from .model import PermittedCharacteristic, ServiceMembership, ServiceMembershipTables, ServiceUuidRow

_SERVICE_UUIDS = Path("bluetooth_sig/assigned_numbers/uuids/service_uuids.yaml")
_CHARACTERISTIC_UUIDS = Path("bluetooth_sig/assigned_numbers/uuids/characteristic_uuids.yaml")
_BATTERY_SERVICE_ID = "org.bluetooth.service.battery_service"


def _characteristic_index(records: tuple[AssignedUuid, ...]) -> tuple[dict[str, AssignedUuid], dict[str, AssignedUuid]]:
    by_identifier: dict[str, AssignedUuid] = {}
    by_name: dict[str, AssignedUuid] = {}
    for record in records:
        by_identifier[record.identifier] = record
        if record.name in by_name:
            raise GssSourceError(f"duplicate characteristic name {record.name}")
        by_name[record.name] = record
    return by_identifier, by_name


def _permitted_characteristic(
    identifier: str,
    characteristics: dict[str, AssignedUuid],
    *,
    owner: str,
) -> PermittedCharacteristic:
    record = characteristics.get(identifier)
    if record is None:
        raise GssSourceError(f"{owner} characteristic {identifier} has no assigned UUID")
    return PermittedCharacteristic(identifier=record.identifier, uuid=record.uuid)


def _sorted_characteristics(
    identifiers: tuple[str, ...],
    characteristics: dict[str, AssignedUuid],
    *,
    owner: str,
) -> tuple[PermittedCharacteristic, ...]:
    rows = tuple(_permitted_characteristic(identifier, characteristics, owner=owner) for identifier in identifiers)
    uuids = [row.uuid for row in rows]
    if len(uuids) != len(set(uuids)):
        raise GssSourceError(f"{owner} duplicate characteristic UUID")
    return tuple(sorted(rows, key=lambda row: row.uuid))


def _membership_from_yaml(
    root: Path,
    services: dict[str, ServiceUuidRow],
    characteristics: dict[str, AssignedUuid],
) -> dict[str, ServiceMembership]:
    memberships: dict[str, ServiceMembership] = {}
    for path in iter_permitted_characteristics_paths(root):
        for row in read_permitted_characteristics(path):
            service = services.get(row.service)
            if row.service in memberships:
                raise GssSourceError(f"duplicate membership table for {row.service}")
            memberships[row.service] = ServiceMembership(
                service_identifier=row.service,
                service_uuid=None if service is None else service.uuid,
                characteristics=_sorted_characteristics(
                    row.characteristics,
                    characteristics,
                    owner=row.service,
                ),
            )
    return memberships


def _battery_membership(
    root: Path,
    services: dict[str, ServiceUuidRow],
    characteristics_by_name: dict[str, AssignedUuid],
    memberships: dict[str, ServiceMembership],
) -> ServiceMembership:
    if _BATTERY_SERVICE_ID in memberships:
        raise GssSourceError("Battery Service already has a permitted-characteristics YAML table")
    service = services.get(_BATTERY_SERVICE_ID)
    if service is None:
        raise GssSourceError(f"{_BATTERY_SERVICE_ID} is not an assigned service UUID")
    names = read_battery_service_table_3_1_names(battery_service_table_path(root))
    identifiers: list[str] = []
    for name in names:
        record = characteristics_by_name.get(name)
        if record is None:
            raise GssSourceError(f"Battery Service Table 3.1 name {name} has no assigned characteristic")
        identifiers.append(record.identifier)
    characteristics = {record.identifier: record for record in characteristics_by_name.values()}
    return ServiceMembership(
        service_identifier=service.identifier,
        service_uuid=service.uuid,
        characteristics=_sorted_characteristics(
            tuple(identifiers),
            characteristics,
            owner=_BATTERY_SERVICE_ID,
        ),
    )


def normalise_service_membership(root: Path) -> ServiceMembershipTables:
    """Read service UUID rows and every permitted-characteristic membership table.

    Args:
        root: Repository root that contains the SIG submodule and the retained
            Battery Service 1.1 Table 3.1 extract.

    Returns:
        Service rows sorted by UUID, and membership tables sorted by service UUID.

    Raises:
        GssSourceError: If a source row is missing, duplicated, or cannot be joined
            to an assigned UUID.
        OSError: If a source file cannot be read.
    """
    service_records = read_assigned_entries(root / _SERVICE_UUIDS, key_name="service UUID")
    services = tuple(
        sorted(
            (
                ServiceUuidRow(uuid=record.uuid, name=record.name, identifier=record.identifier)
                for record in service_records
            ),
            key=lambda row: row.uuid,
        )
    )
    services_by_id = {row.identifier: row for row in services}
    characteristic_records = read_characteristic_records(root / _CHARACTERISTIC_UUIDS)
    characteristics_by_id, characteristics_by_name = _characteristic_index(characteristic_records)
    memberships = _membership_from_yaml(root, services_by_id, characteristics_by_id)
    memberships[_BATTERY_SERVICE_ID] = _battery_membership(
        root,
        services_by_id,
        characteristics_by_name,
        memberships,
    )
    ordered = tuple(
        sorted(
            memberships.values(),
            key=lambda row: (row.service_uuid is None, row.service_uuid or 0, row.service_identifier),
        )
    )
    return ServiceMembershipTables(services=services, memberships=ordered)
