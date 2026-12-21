"""Lay out typed C members from resolved IR fields."""

from __future__ import annotations

from dataclasses import replace

from tools.gss_ir.normalise.utf8 import ATT_MAX_VALUE_OCTETS
from tools.gss_ir.v1 import SUBBYTE_WIDTHS, IrDocument, ScalarField, UuidKind, ValueSet, WireType

from .model import EmitError, _Characteristic, _Member
from .names import _enum_type, _pascal, _short_name

_INTEGER_LAYOUT: dict[WireType, tuple[str, int, int, str]] = {
    WireType.UINT8: ("uint8_t", 1, 1, "BTSIG_VALUE_UINT8"),
    WireType.UINT16: ("uint16_t", 2, 2, "BTSIG_VALUE_UINT16"),
    WireType.UINT24: ("uint32_t", 4, 4, "BTSIG_VALUE_UINT32"),
    WireType.UINT32: ("uint32_t", 4, 4, "BTSIG_VALUE_UINT32"),
    WireType.UINT48: ("uint64_t", 8, 8, "BTSIG_VALUE_UINT64"),
    WireType.UINT64: ("uint64_t", 8, 8, "BTSIG_VALUE_UINT64"),
    WireType.UINT128: ("btsig_uint128", 16, 1, "BTSIG_VALUE_UINT128"),
    WireType.SINT8: ("int8_t", 1, 1, "BTSIG_VALUE_SINT8"),
    WireType.SINT16: ("int16_t", 2, 2, "BTSIG_VALUE_SINT16"),
    WireType.SINT24: ("int32_t", 4, 4, "BTSIG_VALUE_SINT32"),
    WireType.SINT32: ("int32_t", 4, 4, "BTSIG_VALUE_SINT32"),
    WireType.SIGNED_MAGNITUDE32: ("int32_t", 4, 4, "BTSIG_VALUE_SINT32"),
    WireType.BOOLEAN8: ("uint8_t", 1, 1, "BTSIG_VALUE_UINT8"),
    WireType.BOOLEAN16: ("uint16_t", 2, 2, "BTSIG_VALUE_UINT16"),
    WireType.BOOLEAN24: ("uint32_t", 4, 4, "BTSIG_VALUE_UINT32"),
    WireType.BOOLEAN32: ("uint32_t", 4, 4, "BTSIG_VALUE_UINT32"),
    **dict.fromkeys(SUBBYTE_WIDTHS, ("uint8_t", 1, 1, "BTSIG_VALUE_UINT8")),
}


_REAL_WIRE = frozenset({WireType.MEDFLOAT16, WireType.MEDFLOAT32, WireType.FLOAT32})


_SCALED_LAYOUT = ("double", 8, 8, "BTSIG_VALUE_DOUBLE")


# btsig_uuid is a 4-octet kind and a 16-octet union (btsig/types/uuid.h).
_UUID_SIZE = 20


_UUID_ALIGN = 4


# btsig_scalar_value: a 4-octet kind, 4 octets of padding, and a 16-octet payload.
_SCALAR_SIZE = 24
_SCALAR_ALIGN = 8


_INT32_MIN = -(2**31)


_INT32_MAX = 2**31 - 1


_UINT32_MAX = 2**32 - 1


def _stored_utf8_bytes(capacity: int) -> int:
    raw = 2 + capacity
    return (raw + 1) // 2 * 2


def _enum_storage(field: ScalarField) -> tuple[str, int, int, str]:
    """Member C type, size, alignment, and codec value kind.

    A flags mask is unsigned so bit 31 stays a positive value. A closed code
    set stays signed when every code fits in int. Named enumerators remain
    constants. C11 gives an enum no underlying type, and ARM EABI GCC may
    store a small enum in one octet, so the public member uses a fixed-width
    integer whose size matches the codec store.
    """
    values = [item.value for item in field.enumerators]
    low = min(values)
    high = max(values)
    if field.value_set is ValueSet.FLAGS or low < _INT32_MIN or high > _INT32_MAX:
        if low < 0:
            raise EmitError(f"{field.name}: signed enumerators do not fit in int32")
        if high > _UINT32_MAX:
            return ("uint64_t", 8, 8, "BTSIG_VALUE_UINT64")
        return ("uint32_t", 4, 4, "BTSIG_VALUE_UINT32")
    return ("int32_t", 4, 4, "BTSIG_VALUE_SINT32")


def _scalar_storage(field: ScalarField) -> tuple[str, int, int, str]:
    if field.uuid_kind is UuidKind.UUID16:
        return ("btsig_uuid16", 2, 2, "BTSIG_VALUE_UINT16")
    if field.uuid_kind is UuidKind.UUID32:
        return ("btsig_uuid32", 4, 4, "BTSIG_VALUE_UINT32")
    if field.uuid_kind is UuidKind.UUID128:
        return ("btsig_uuid128", 16, 1, "BTSIG_VALUE_UINT128")
    transform = field.transform
    scaled = field.wire_type in _REAL_WIRE or (
        transform is not None
        and not (transform.coefficient == 1 and transform.decimal_exponent == 0 and transform.binary_exponent == 0)
    )
    return _SCALED_LAYOUT if scaled else _INTEGER_LAYOUT[field.wire_type]


def _variant_storage(document: IrDocument) -> dict[str, tuple[str, int, int, str]]:
    """Member storage for each name shared by two variants: the wider of the two."""
    grouped: dict[str, list[ScalarField]] = {}
    for field in document.fields:
        grouped.setdefault(field.name, []).append(field)
    widest: dict[str, tuple[str, int, int, str]] = {}
    for name, variants in grouped.items():
        if len(variants) == 1:
            continue
        storages = [_scalar_storage(variant) for variant in variants]
        if len({storage[3] == _SCALED_LAYOUT[3] for storage in storages}) != 1:
            raise EmitError(f"{name}: variants differ in member type")
        widest[name] = max(storages, key=lambda storage: storage[1])
    return widest


def _document_variants(members: list[_Member]) -> list[_Member]:
    """Give the struct member of a variant pair the description of both variants."""
    joined: dict[str, list[str]] = {}
    for member in members:
        if member.name in {other.name for other in members if other.shares_member}:
            joined.setdefault(member.name, []).append(member.description)
    return [
        replace(member, description="\n\n".join(joined[member.name]))
        if member.name in joined and not member.shares_member
        else member
        for member in members
    ]


def _aligned_offset(offset: int, align: int) -> int:
    return (offset + align - 1) // align * align


def _attached_member(field: ScalarField, offset: int) -> _Member:
    return _Member(
        name=field.name,
        c_type="btsig_scalar_value",
        size=_SCALAR_SIZE,
        align=_SCALAR_ALIGN,
        value_kind="BTSIG_VALUE_SCALAR",
        offset=_aligned_offset(offset, _SCALAR_ALIGN),
        wire=field.wire_type,
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=0,
        minimum=0,
        maximum=0,
        description=field.description,
        unit=None,
        sentinels=(),
        presence=field.presence,
        presence_codes=() if field.presence is None else field.presence.codes,
        cpp_type="btsig_scalar_value",
        rfu=field.rfu,
    )


def _tail_member(field: ScalarField, offset: int) -> _Member:
    capacity = 0
    c_type, size, align, kind = "btsig_uuid", _UUID_SIZE, _UUID_ALIGN, "BTSIG_VALUE_UUID"
    if field.wire_type is WireType.UTF8:
        # A characteristic that states no maximum still cannot exceed one attribute value.
        capacity = ATT_MAX_VALUE_OCTETS if field.utf8_capacity is None else field.utf8_capacity
        c_type, size, align, kind = "uint16_t", _stored_utf8_bytes(capacity), 2, "BTSIG_VALUE_UTF8"
    return _Member(
        name=field.name,
        c_type=c_type,
        size=size,
        align=align,
        value_kind=kind,
        offset=_aligned_offset(offset, align),
        wire=field.wire_type,
        coefficient=1,
        decimal_exponent=0,
        binary_exponent=0,
        minimum=0,
        maximum=0,
        description=field.description,
        unit=field.unit,
        sentinels=field.sentinels,
        utf8_capacity=capacity,
        cpp_type=c_type,
        rfu=field.rfu,
    )


def _scalar_member(
    field: ScalarField,
    *,
    offset: int,
    first: _Member | None,
    storage: tuple[str, int, int, str],
    c_enum_type: str,
    enum_shared: bool,
    pascal_name: str,
) -> _Member:
    c_type, size, align, kind = storage
    cpp_type = c_type if field.value_set is None else _enum_type(field.name, pascal_name)
    c_enum_is_typedef = False
    if field.value_set is not None and field.array is None:
        c_type, size, align, kind = _enum_storage(field)
        # ISO C restricts enumerator values to int. A wider mask is a typedef.
        c_enum_is_typedef = any(item.value > _INT32_MAX for item in field.enumerators)
    transform = field.transform
    return _Member(
        name=field.name,
        c_type=c_type,
        size=size,
        align=align,
        value_kind=kind,
        offset=_aligned_offset(offset, align) if first is None else first.offset,
        wire=field.wire_type,
        coefficient=1 if transform is None else transform.coefficient,
        decimal_exponent=0 if transform is None else transform.decimal_exponent,
        binary_exponent=0 if transform is None else transform.binary_exponent,
        minimum=field.minimum,
        maximum=field.maximum,
        description=field.description,
        unit=field.unit,
        sentinels=field.sentinels,
        cpp_type=cpp_type,
        c_enum_type=c_enum_type,
        c_enum_is_typedef=c_enum_is_typedef,
        enumerators=field.enumerators,
        value_set=field.value_set,
        enum_shared=enum_shared,
        bit_offset=field.bit_offset,
        bit_width=field.bit_width,
        presence=field.presence,
        presence_codes=() if field.presence is None else field.presence.codes,
        shares_member=first is not None,
        array=field.array,
        uuid_kind=field.uuid_kind,
        rfu=field.rfu,
    )


def _layout(
    document: IrDocument,
    enum_names: dict[tuple[str, str], str],
    shared_enums: frozenset[str],
) -> _Characteristic:
    short = _short_name(document.identifier)
    pascal_name = _pascal(short)
    offset = 0
    max_align = 1
    members: list[_Member] = []
    variant_storage = _variant_storage(document)
    placed: dict[str, _Member] = {}
    for field in document.fields:
        if field.wire_type in {WireType.UTF8, WireType.GATT_UUID}:
            member = _tail_member(field, offset)
        elif field.wire_type is WireType.ATTACHED_CHARACTERISTIC:
            member = _attached_member(field, offset)
        else:
            c_enum_type = "" if field.value_set is None else enum_names[(document.identifier, field.name)]
            member = _scalar_member(
                field,
                offset=offset,
                first=placed.get(field.name),
                storage=variant_storage.get(field.name, _scalar_storage(field)),
                c_enum_type=c_enum_type,
                enum_shared=c_enum_type in shared_enums,
                pascal_name=pascal_name,
            )
            if not member.shares_member:
                if field.array:
                    align = max(2, member.align)
                    size = _aligned_offset(2, member.align) + field.array.capacity * member.size
                    member = replace(
                        member, align=align, offset=_aligned_offset(offset, align), size=_aligned_offset(size, align)
                    )
                placed[field.name] = member
        members.append(member)
        if not member.shares_member:
            offset = member.offset + member.size
            max_align = max(max_align, member.align)
    members = _document_variants(members)
    total = _aligned_offset(offset, max_align)
    unit_ids = {member.unit.identifier if member.unit is not None else None for member in members}
    unit = unit_ids.pop() if len(unit_ids) == 1 else None
    assert (document.uuid is None) != (document.ad_type is None)
    return _Characteristic(
        name=short,
        pascal_name=pascal_name,
        identifier=document.identifier,
        description=document.description,
        uuid=document.uuid,
        ad_type=document.ad_type,
        c_struct=f"btsig_{short}",
        size=total,
        unit=unit,
        members=tuple(members),
    )
