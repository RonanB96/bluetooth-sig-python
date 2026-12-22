"""Immutable normalised service UUID and membership tables."""

from __future__ import annotations

import msgspec


class ServiceUuidRow(msgspec.Struct, frozen=True, kw_only=True):
    """One assigned GATT service UUID, display name, and identifier."""

    uuid: int
    name: str
    identifier: str


class PermittedCharacteristic(msgspec.Struct, frozen=True, kw_only=True):
    """One characteristic identifier and UUID permitted on a service."""

    identifier: str
    uuid: int


class ServiceMembership(msgspec.Struct, frozen=True, kw_only=True):
    """Permitted characteristics for one service identifier.

    ``service_uuid`` is absent when the permitted-characteristics YAML names a
    service that ``service_uuids.yaml`` does not assign.
    """

    service_identifier: str
    service_uuid: int | None
    characteristics: tuple[PermittedCharacteristic, ...]


class ServiceMembershipTables(msgspec.Struct, frozen=True, kw_only=True):
    """Sorted service UUID rows and membership tables consumed by C emission."""

    services: tuple[ServiceUuidRow, ...]
    memberships: tuple[ServiceMembership, ...]
