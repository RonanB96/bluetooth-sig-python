"""Immutable working layouts and emission errors."""

from __future__ import annotations

from dataclasses import dataclass

from tools.gss_ir.v1 import ArraySpec, Enumerator, Presence, Sentinel, UnitRef, UuidKind, ValueSet, WireType


class EmitError(RuntimeError):
    """IR could not be emitted."""

    def __init__(self, detail: str) -> None:
        """Initialise the error with a diagnostic detail."""
        super().__init__(detail)
        self.detail = detail


@dataclass(frozen=True, kw_only=True)
class _Member:
    name: str
    c_type: str
    size: int
    align: int
    value_kind: str
    offset: int
    wire: WireType
    coefficient: int
    decimal_exponent: int
    binary_exponent: int
    minimum: int
    maximum: int
    description: str
    unit: UnitRef | None
    sentinels: tuple[Sentinel, ...]
    utf8_capacity: int = 0
    array: ArraySpec | None = None
    uuid_kind: UuidKind | None = None
    cpp_type: str = ""
    c_enum_type: str = ""
    c_enum_is_typedef: bool = False
    enumerators: tuple[Enumerator, ...] = ()
    value_set: ValueSet | None = None
    enum_shared: bool = False
    bit_offset: int = 0
    bit_width: int = 0
    presence: Presence | None = None
    presence_codes: tuple[int, ...] = ()
    # The second variant of a pair stores into the first variant's member.
    shares_member: bool = False
    rfu: bool = False


@dataclass(frozen=True, kw_only=True)
class _Characteristic:
    name: str
    pascal_name: str
    identifier: str
    description: str
    uuid: int | None
    ad_type: int | None = None
    remainder: bool = False
    gatt: bool = False
    c_struct: str
    size: int
    unit: str | None
    members: tuple[_Member, ...]
