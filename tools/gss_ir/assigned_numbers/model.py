"""Immutable normalised Assigned Numbers display-name tables."""

from __future__ import annotations

import msgspec


class AssignedNumericName(msgspec.Struct, frozen=True, kw_only=True):
    """One exact numeric assignment and its UTF-8 display name."""

    value: int
    name: str


class AssignedNumbers(msgspec.Struct, frozen=True, kw_only=True):
    """Sorted Assigned Numbers tables consumed by C emission."""

    companies: tuple[AssignedNumericName, ...]
    services: tuple[AssignedNumericName, ...]
    appearances: tuple[AssignedNumericName, ...]
