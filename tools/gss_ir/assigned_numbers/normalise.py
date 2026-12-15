"""Normalise authoritative Assigned Numbers names into exact numeric tables."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.sources import (
    AssignedName,
    GssSourceError,
    read_appearance_values,
    read_assigned_entries,
    read_company_identifiers,
)

from .model import AssignedNumbers, AssignedNumericName


def _sorted_unique(
    records: tuple[AssignedName, ...] | tuple[AssignedNumericName, ...], *, owner: str
) -> tuple[AssignedNumericName, ...]:
    found: dict[int, str] = {}
    for record in records:
        if record.value in found:
            raise GssSourceError(f"{owner} duplicate value 0x{record.value:04X}")
        found[record.value] = record.name
    return tuple(AssignedNumericName(value=value, name=name) for value, name in sorted(found.items()))


def normalise_assigned_numbers(root: Path) -> AssignedNumbers:
    """Read and sort the Assigned Numbers name tables used by the C library."""
    company_path = root / "bluetooth_sig/assigned_numbers/company_identifiers/company_identifiers.yaml"
    appearance_path = root / "bluetooth_sig/assigned_numbers/core/appearance_values.yaml"
    service_path = root / "bluetooth_sig/assigned_numbers/uuids/service_uuids.yaml"
    service_class_path = root / "bluetooth_sig/assigned_numbers/uuids/service_class.yaml"
    companies = _sorted_unique(read_company_identifiers(company_path), owner="company identifiers")
    appearances = _sorted_unique(read_appearance_values(appearance_path), owner="Appearance")
    service_records = (
        *read_assigned_entries(service_path, key_name="service UUID"),
        *read_assigned_entries(service_class_path, key_name="service-class UUID"),
    )
    services = _sorted_unique(
        tuple(AssignedNumericName(value=record.uuid, name=record.name) for record in service_records),
        owner="service UUIDs",
    )
    return AssignedNumbers(companies=companies, services=services, appearances=appearances)
