"""IR schema version 1: the fixed-field document in ADR-0003."""

from __future__ import annotations

import re
from enum import Enum

import msgspec

IR_VERSION = 1
IDENTIFIER_PREFIX = "org.bluetooth.characteristic."
AD_TYPE_PREFIX = "org.bluetooth.ad_type."
SERVICE_DATA_PREFIX = "org.bluetooth.service_data."
DESCRIPTOR_PREFIX = "org.bluetooth.descriptor."
UNIT_PREFIX = "org.bluetooth.unit."
UUID16_MAX = 0xFFFF
AD_TYPE_MAX = 0xFF
BITS_PER_OCTET = 8
PRESENCE_CODE_MAX = 15

_SNAKE_CASE = re.compile(r"[a-z][a-z0-9_]*\Z")


class IrErrorCode(str, Enum):
    """Stable build-time IR contract error codes."""

    INVALID_SCHEMA = "invalid_schema"
    UNSUPPORTED_VERSION = "unsupported_version"
    SEMANTIC_VIOLATION = "semantic_violation"
    NON_CANONICAL = "non_canonical"


class IrContractError(ValueError):
    """An IR document violated the versioned contract."""

    def __init__(self, code: IrErrorCode, detail: str) -> None:
        """Initialise an error with a stable code and diagnostic detail."""
        super().__init__(f"{code.value}: {detail}")
        self.code = code
        self.detail = detail


class ContractStruct(
    msgspec.Struct,
    frozen=True,
    kw_only=True,
    forbid_unknown_fields=True,
    omit_defaults=True,
):
    """Immutable closed-schema representation."""


class WireType(str, Enum):
    """Fixed-width wire types named by ADR-0003.

    Boolean widths are bitfields stored as unsigned integers. ``medfloat16``,
    ``medfloat32``, and ``float32`` store the little-endian bit pattern; the
    generated member is the decoded ``double``.
    """

    UINT8 = "uint8"
    UINT16 = "uint16"
    UINT24 = "uint24"
    UINT32 = "uint32"
    UINT48 = "uint48"
    UINT64 = "uint64"
    UINT128 = "uint128"
    SIGNED_MAGNITUDE32 = "signed_magnitude32"
    SINT8 = "sint8"
    SINT16 = "sint16"
    SINT24 = "sint24"
    SINT32 = "sint32"
    BOOLEAN8 = "boolean8"
    BOOLEAN16 = "boolean16"
    BOOLEAN24 = "boolean24"
    BOOLEAN32 = "boolean32"
    MEDFLOAT16 = "medfloat16"
    MEDFLOAT32 = "medfloat32"
    FLOAT32 = "float32"
    UTF8 = "utf8"
    UINT1 = "uint1"
    UINT2 = "uint2"
    UINT3 = "uint3"
    GATT_UUID = "gatt_uuid"
    UINT5 = "uint5"
    UINT4 = "uint4"
    UINT6 = "uint6"
    UINT7 = "uint7"
    # Format copied from the characteristic a GATT descriptor is attached to.
    ATTACHED_CHARACTERISTIC = "attached_characteristic"


SUBBYTE_WIDTHS = {WireType(f"uint{bits}"): bits for bits in range(1, BITS_PER_OCTET)}


WIRE_SIZE_BYTES: dict[WireType, int] = {
    WireType.UINT8: 1,
    WireType.UINT16: 2,
    WireType.UINT24: 3,
    WireType.UINT32: 4,
    WireType.UINT48: 6,
    WireType.UINT64: 8,
    WireType.UINT128: 16,
    WireType.SINT8: 1,
    WireType.SINT16: 2,
    WireType.SINT24: 3,
    WireType.SINT32: 4,
    WireType.SIGNED_MAGNITUDE32: 4,
    WireType.BOOLEAN8: 1,
    WireType.BOOLEAN16: 2,
    WireType.BOOLEAN24: 3,
    WireType.BOOLEAN32: 4,
    WireType.MEDFLOAT16: 2,
    WireType.MEDFLOAT32: 4,
    WireType.FLOAT32: 4,
}


class SentinelMeaning(str, Enum):
    """Sentinel meanings defined for this schema version."""

    NOT_KNOWN = "not_known"
    NOT_VALID = "not_valid"
    NOT_CONFIGURED = "not_configured"
    OR_GREATER = "or_greater"
    NOT_AVAILABLE = "not_available"


class Transform(ContractStruct, frozen=True):
    """Exact transform: decoded = raw * coefficient * 10^decimal_exponent * 2^binary_exponent."""

    coefficient: int = 1
    decimal_exponent: int = 0
    binary_exponent: int = 0


class UnitRef(ContractStruct, frozen=True):
    """Assigned unit joined onto a field."""

    identifier: str
    uuid: int


class Sentinel(ContractStruct, frozen=True):
    """One raw sentinel and its meaning."""

    raw_value: int
    meaning: SentinelMeaning


class ValueSet(str, Enum):
    """How a field's named constants combine.

    ``enumeration`` is one code. ``flags`` is a set of independent bits.
    """

    ENUMERATION = "enumeration"
    FLAGS = "flags"


class UuidKind(str, Enum):
    """Fixed UUID aliases represented by otherwise ordinary integer wire types."""

    UUID16 = "uuid16"
    UUID32 = "uuid32"
    UUID128 = "uuid128"


class Enumerator(ContractStruct, frozen=True):
    """One named constant stored in a field.

    An enumeration stores the raw code. A flags set stores the single-bit mask.
    """

    name: str
    value: int


class Presence(ContractStruct, frozen=True):
    """The field is on the wire only when the leading field selects it.

    ``bit`` indexes the raw flags word. ``when_set`` is true when a set bit presents the field
    and false when a clear bit does. ``codes`` is a non-empty set of leading-field values;
    when it is set, the bit form is unused.
    """

    bit: int
    when_set: bool
    codes: tuple[int, ...] = ()


class ArraySpec(ContractStruct, frozen=True):
    """Bounds in elements; a count prefix is the immediately preceding unsigned scalar."""

    minimum: int
    capacity: int
    count_prefixed: bool = False


ARRAY_ELEMENTS = frozenset(
    {
        WireType.BOOLEAN8,
        WireType.UINT8,
        WireType.SINT8,
        WireType.UINT16,
        WireType.SINT16,
        WireType.UINT32,
        WireType.SINT32,
        WireType.UINT48,
        WireType.UINT128,
    }
)


class ScalarField(ContractStruct, frozen=True):
    """One resolved field in wire order.

    Integer, boolean, and real fields store a raw ``minimum`` and ``maximum``.
    A UTF-8 field stores ``0`` for both. ``utf8_capacity`` is the octet maximum:
    ``N`` for ``utf8s{N}`` or the high end of a size range starting at 0. A
    ``variable`` size with no maximum omits it. ``enumerators`` is empty unless
    ``value_set`` is ``enumeration`` or ``flags``. ``description`` retains the
    source field description for generated API documentation.
    """

    name: str
    wire_type: WireType
    minimum: int
    maximum: int
    description: str = ""
    transform: Transform | None = None
    unit: UnitRef | None = None
    sentinels: tuple[Sentinel, ...] = ()
    utf8_capacity: int | None = None
    enumerators: tuple[Enumerator, ...] = ()
    value_set: ValueSet | None = None
    uuid_kind: UuidKind | None = None
    # A named or reserved slice extracted from the preceding wire word. Both stay 0 when
    # this field is its own wire value.
    bit_offset: int = 0
    bit_width: int = 0
    # Absent means the field is always on the wire. A gated field that is absent decodes to zero.
    presence: Presence | None = None
    array: ArraySpec | None = None
    # True when the schema describes this field as Reserved for Future Use.
    rfu: bool = False


class Provenance(ContractStruct, frozen=True):
    """Trace from the document back to the SIG YAML file."""

    source_path: str
    source_identifier: str


class DocumentKind(str, Enum):
    """Whether the document translates a characteristic, AD type, remainder, or GATT descriptor."""

    CHARACTERISTIC = "characteristic"
    AD_TYPE = "ad_type"
    SERVICE_DATA_REMAINDER = "service_data_remainder"
    GATT_DESCRIPTOR = "gatt_descriptor"


class IrDocument(ContractStruct, frozen=True, kw_only=True):
    """One characteristic, advertising-data, remainder, or GATT descriptor document.

    ``kind`` and ``ad_type`` default so a characteristic document encodes without them.
    A characteristic identity is ``uuid``. An advertising-data identity is ``ad_type``.
    A Service Data remainder identity is the service ``uuid`` plus ``kind``.
    A GATT descriptor identity is the descriptor ``uuid``.
    """

    schema_version: int
    identifier: str
    uuid: int | None = None
    provenance: Provenance
    fields: tuple[ScalarField, ...]
    description: str = ""
    kind: DocumentKind = DocumentKind.CHARACTERISTIC
    ad_type: int | None = None


_DECODER = msgspec.json.Decoder(IrDocument, strict=True)


def _semantic_error(detail: str) -> IrContractError:
    return IrContractError(IrErrorCode.SEMANTIC_VIOLATION, detail)


def _check_uuid16(value: int, location: str) -> None:
    if value < 0 or value > UUID16_MAX:
        raise _semantic_error(f"{location} must be a 16-bit UUID")


def _validate_field(field: ScalarField) -> None:
    if _SNAKE_CASE.fullmatch(field.name) is None:
        raise _semantic_error(f"field name '{field.name}' must be snake_case")
    if field.minimum > field.maximum:
        raise _semantic_error(f"{field.name}: minimum exceeds maximum")
    if field.wire_type is WireType.UTF8:
        if field.minimum != 0 or field.maximum != 0:
            raise _semantic_error(f"{field.name}: utf8 has no integer range")
        if field.utf8_capacity is not None and field.utf8_capacity <= 0:
            raise _semantic_error(f"{field.name}: utf8 capacity must be positive")
    elif field.utf8_capacity is not None:
        raise _semantic_error(f"{field.name}: utf8 capacity is only valid for utf8")
    if field.wire_type is WireType.GATT_UUID and (field.minimum != 0 or field.maximum != 0):
        raise _semantic_error(f"{field.name}: gatt_uuid has no integer range")
    if field.wire_type is WireType.ATTACHED_CHARACTERISTIC:
        if field.minimum != 0 or field.maximum != 0:
            raise _semantic_error(f"{field.name}: attached characteristic has no integer range")
        if field.transform or field.unit or field.sentinels or field.value_set or field.bit_width or field.array:
            raise _semantic_error(f"{field.name}: attached characteristic cannot carry scalar concerns")
    uuid_wire_types = {
        UuidKind.UUID16: WireType.UINT16,
        UuidKind.UUID32: WireType.UINT32,
        UuidKind.UUID128: WireType.UINT128,
    }
    if field.uuid_kind is not None:
        if field.wire_type is not uuid_wire_types[field.uuid_kind]:
            raise _semantic_error(f"{field.name}: {field.uuid_kind.value} has the wrong wire type")
        if field.transform or field.unit or field.sentinels or field.value_set or field.bit_width:
            raise _semantic_error(f"{field.name}: fixed UUID cannot carry scalar concerns")
    if field.transform is not None and field.transform.coefficient == 0:
        raise _semantic_error(f"{field.name}: transform coefficient must not be zero")
    if field.unit is not None:
        if not field.unit.identifier.startswith(UNIT_PREFIX):
            raise _semantic_error(f"{field.name}: unit identifier must use the unit prefix")
        _check_uuid16(field.unit.uuid, f"{field.name} unit uuid")
    seen_raw: set[int] = set()
    for sentinel in field.sentinels:
        if sentinel.raw_value in seen_raw:
            raise _semantic_error(f"{field.name}: duplicate sentinel raw value {sentinel.raw_value}")
        seen_raw.add(sentinel.raw_value)
    span = field.bit_offset + field.bit_width
    if field.bit_width < 0 or field.bit_offset < 0 or span > BITS_PER_OCTET * BITS_PER_OCTET:
        raise _semantic_error(f"{field.name}: bit span does not fit in 64 bits")
    if field.bit_width == 0 and field.bit_offset != 0:
        raise _semantic_error(f"{field.name}: bit offset requires a bit width")
    if field.bit_width != 0:
        capacity = WIRE_SIZE_BYTES.get(field.wire_type, 0) * BITS_PER_OCTET
        if not field.wire_type.value.startswith("uint") or capacity < field.bit_width:
            raise _semantic_error(f"{field.name}: bit slice requires a fitting unsigned integer")
        if field.minimum < 0 or field.maximum >= 1 << field.bit_width:
            raise _semantic_error(f"{field.name}: range does not fit the bit slice")
        if field.transform is not None or field.sentinels or field.unit is not None:
            raise _semantic_error(f"{field.name}: bit slice cannot carry transforms, sentinels or units")
    _validate_enumerators(field)


def _validate_enumerators(field: ScalarField) -> None:
    if field.value_set is None:
        if field.enumerators:
            raise _semantic_error(f"{field.name}: enumerators require a value set")
        return
    if (
        field.wire_type in (WireType.UTF8, WireType.GATT_UUID, WireType.ATTACHED_CHARACTERISTIC)
        or field.uuid_kind is not None
    ):
        raise _semantic_error(f"{field.name}: {field.wire_type.value} has no enumerators")
    if not field.enumerators:
        raise _semantic_error(f"{field.name}: value set has no enumerators")
    names: set[str] = set()
    values: set[int] = set()
    for enumerator in field.enumerators:
        if _SNAKE_CASE.fullmatch(enumerator.name) is None:
            raise _semantic_error(f"{field.name}: enumerator '{enumerator.name}' must be snake_case")
        if enumerator.name in names:
            raise _semantic_error(f"{field.name}: duplicate enumerator name '{enumerator.name}'")
        names.add(enumerator.name)
        if enumerator.value in values:
            raise _semantic_error(f"{field.name}: duplicate enumerator value {enumerator.value}")
        values.add(enumerator.value)
        if enumerator.value < field.minimum or enumerator.value > field.maximum:
            raise _semantic_error(f"{field.name}: enumerator {enumerator.value} is outside the field range")
        if field.value_set is ValueSet.FLAGS and (enumerator.value <= 0 or enumerator.value & (enumerator.value - 1)):
            raise _semantic_error(f"{field.name}: flag {enumerator.value} is not one bit")


def with_presence(field: ScalarField, presence: Presence) -> ScalarField:
    """Return the field gated by ``presence``."""
    return msgspec.structs.replace(field, presence=presence)


def with_array(field: ScalarField, array: ArraySpec) -> ScalarField:
    """Use the scalar as the element of the specified array."""
    return msgspec.structs.replace(field, array=array)


def with_uuid_kind(field: ScalarField, uuid_kind: UuidKind) -> ScalarField:
    """Attach a fixed UUID semantic kind without changing the ordinary wire type."""
    return msgspec.structs.replace(field, uuid_kind=uuid_kind)


def with_range(field: ScalarField, minimum: int, maximum: int) -> ScalarField:
    """Replace the field's raw range."""
    return msgspec.structs.replace(field, minimum=minimum, maximum=maximum)


def with_rfu(field: ScalarField, rfu: bool = True) -> ScalarField:
    """Mark whether the field is described as Reserved for Future Use."""
    return msgspec.structs.replace(field, rfu=rfu)


def with_name(field: ScalarField, name: str) -> ScalarField:
    """Return the field with a different name."""
    return msgspec.structs.replace(field, name=name)


def with_cited_format(field: ScalarField, cited: ScalarField) -> ScalarField:
    """Copy cited value constraints. Name, description and presence stay local."""
    return msgspec.structs.replace(
        field,
        wire_type=cited.wire_type,
        minimum=cited.minimum,
        maximum=cited.maximum,
        transform=cited.transform,
        unit=cited.unit,
        sentinels=cited.sentinels,
        enumerators=cited.enumerators,
        value_set=cited.value_set,
        bit_offset=cited.bit_offset,
        bit_width=cited.bit_width,
        array=cited.array,
        utf8_capacity=cited.utf8_capacity,
        uuid_kind=cited.uuid_kind,
    )


def are_variants(first: ScalarField, second: ScalarField) -> bool:
    """True when two same-named fields are the two variants one flag bit selects between."""
    one, other = first.presence, second.presence
    return (
        one is not None
        and other is not None
        and one.bit == other.bit
        and one.when_set != other.when_set
        and first.value_set is None
        and second.value_set is None
        and first.array is None
        and second.array is None
    )


def _check_name(field: ScalarField, first_by_name: dict[str, ScalarField], paired: set[str]) -> None:
    """Accept a repeated name only for two variants that one flag bit selects between."""
    earlier = first_by_name.get(field.name)
    if earlier is None:
        first_by_name[field.name] = field
        return
    if field.name in paired or not are_variants(earlier, field):
        raise _semantic_error(f"duplicate field name '{field.name}'")
    paired.add(field.name)


def _check_presence(field: ScalarField, leader: ScalarField, *, gated: bool) -> None:
    gate = field.presence
    if gate is None:
        return
    name = field.name
    if not gated:
        raise _semantic_error(f"{name}: the leading field is always present")
    if field.wire_type in (WireType.UTF8, WireType.GATT_UUID):
        raise _semantic_error(f"{name}: presence applies to a fixed-width scalar")
    if leader.bit_width != 0 or not leader.wire_type.value.startswith(("uint", "boolean")):
        raise _semantic_error(f"{name}: presence needs an unsigned leading flags field")
    if gate.codes:
        if any(code < 0 or code > PRESENCE_CODE_MAX for code in gate.codes) or len(set(gate.codes)) != len(gate.codes):
            raise _semantic_error(f"{name}: presence codes must be unique values from 0 to 15")
        return
    if gate.bit < 0 or gate.bit >= WIRE_SIZE_BYTES.get(leader.wire_type, 0) * BITS_PER_OCTET:
        raise _semantic_error(f"{name}: presence bit {gate.bit} is outside the leading field")


def _require_uuid_identity(document: IrDocument, prefix: str, ad_type_error: str, prefix_error: str) -> None:
    if document.ad_type is not None:
        raise _semantic_error(ad_type_error)
    if not document.identifier.startswith(prefix):
        raise _semantic_error(prefix_error)
    if document.uuid is None:
        raise _semantic_error("uuid must be a 16-bit UUID")
    _check_uuid16(document.uuid, "uuid")


def _validate_kind(document: IrDocument) -> None:
    if document.kind is DocumentKind.CHARACTERISTIC:
        _require_uuid_identity(
            document,
            IDENTIFIER_PREFIX,
            "characteristic document has an AD type",
            "identifier must use the Bluetooth SIG characteristic prefix",
        )
        return
    if document.kind is DocumentKind.AD_TYPE:
        if document.uuid is not None:
            raise _semantic_error("AD type document has a characteristic UUID")
        if document.ad_type is None or document.ad_type < 0 or document.ad_type > AD_TYPE_MAX:
            raise _semantic_error("ad_type must be an 8-bit value")
        if not document.identifier.startswith(AD_TYPE_PREFIX):
            raise _semantic_error("identifier must use the Bluetooth SIG AD type prefix")
        return
    if document.kind is DocumentKind.SERVICE_DATA_REMAINDER:
        _require_uuid_identity(
            document,
            SERVICE_DATA_PREFIX,
            "Service Data remainder document has an AD type",
            "identifier must use the Bluetooth SIG Service Data remainder prefix",
        )
        return
    if document.kind is DocumentKind.GATT_DESCRIPTOR:
        _require_uuid_identity(
            document,
            DESCRIPTOR_PREFIX,
            "GATT descriptor document has an AD type",
            "identifier must use the Bluetooth SIG descriptor prefix",
        )
        return
    raise _semantic_error("document kind is not characteristic, ad_type, service_data_remainder, or gatt_descriptor")


def validate_ir(document: IrDocument) -> None:
    """Validate cross-field invariants that the closed schema does not express.

    Args:
        document: Document already decoded into the schema version 1 types.

    Raises:
        IrContractError: If the version or a semantic rule fails.
    """
    if document.schema_version != IR_VERSION:
        raise IrContractError(
            IrErrorCode.UNSUPPORTED_VERSION,
            f"expected schema_version {IR_VERSION}, got {document.schema_version}",
        )
    _validate_kind(document)
    if not document.provenance.source_path:
        raise _semantic_error("provenance source_path must not be empty")
    if document.provenance.source_identifier != document.identifier:
        raise _semantic_error("provenance source_identifier must match document identifier")
    if not document.fields:
        raise _semantic_error("fields must not be empty")
    leader = document.fields[0]
    first_by_name: dict[str, ScalarField] = {}
    paired: set[str] = set()
    parent: ScalarField | None = None
    occupied = 0
    for index, field in enumerate(document.fields):
        _validate_field(field)
        if field.array is not None:
            _check_array(document.fields, index)
        _check_name(field, first_by_name, paired)
        _check_presence(field, leader, gated=index > 0)
        if field.bit_width == 0:
            parent = field
            occupied = sum(item.value for item in field.enumerators) if field.value_set is ValueSet.FLAGS else 0
            continue
        if parent is None or parent.value_set is not ValueSet.FLAGS:
            raise _semantic_error(f"{field.name}: bit slice requires a preceding flags word")
        if field.presence != parent.presence:
            raise _semantic_error(f"{field.name}: bit slice presence must match its packed word")
        if not parent.wire_type.value.startswith(("uint", "boolean")):
            raise _semantic_error(f"{field.name}: packed word requires an unsigned wire")
        width = WIRE_SIZE_BYTES.get(parent.wire_type, 0) * BITS_PER_OCTET
        if field.bit_offset + field.bit_width > width:
            raise _semantic_error(f"{field.name}: bit slice exceeds its wire word")
        mask = ((1 << field.bit_width) - 1) << field.bit_offset
        if occupied & mask:
            raise _semantic_error(f"{field.name}: bit slice overlaps")
        occupied |= mask


def _check_array(fields: tuple[ScalarField, ...], index: int) -> None:
    field = fields[index]
    array = field.array
    assert array is not None
    if field.wire_type not in ARRAY_ELEMENTS or field.bit_width or field.transform or field.sentinels:
        raise _semantic_error(f"{field.name}: unsupported array element")
    if field.value_set is not None and (
        field.wire_type is not WireType.BOOLEAN8 or field.value_set is not ValueSet.FLAGS
    ):
        raise _semantic_error(f"{field.name}: only Boolean-octet arrays may carry named bits")
    if not (0 <= array.minimum <= array.capacity and 0 < array.capacity <= 512 // WIRE_SIZE_BYTES[field.wire_type]):
        raise _semantic_error(f"{field.name}: invalid array bounds")
    if array.count_prefixed:
        prefix = fields[index - 1]
        if (
            index == 0
            or prefix.wire_type not in (WireType.UINT8, WireType.UINT16, WireType.UINT32)
            or prefix.array
            or prefix.bit_width
            or prefix.presence != field.presence
            or prefix.transform
            or prefix.value_set
            or prefix.sentinels
        ):
            raise _semantic_error(f"{field.name}: invalid count prefix")
    elif array.minimum != array.capacity and index != len(fields) - 1:
        raise _semantic_error(f"{field.name}: remaining-length array must be last")


def encode_ir(document: IrDocument) -> bytes:
    """Encode one validated document as canonical compact UTF-8 JSON.

    Args:
        document: Schema version 1 document.

    Returns:
        Canonical JSON bytes with defaults omitted and no trailing whitespace.

    Raises:
        IrContractError: If semantic validation fails.
    """
    validate_ir(document)
    return msgspec.json.encode(document)


def decode_ir(data: bytes, *, require_canonical: bool = False) -> IrDocument:
    """Decode and validate one schema version 1 document.

    Args:
        data: UTF-8 JSON document.
        require_canonical: Reject a valid document that is not in canonical byte form.

    Returns:
        Validated document.

    Raises:
        IrContractError: If the schema, version, semantics, or canonical form is invalid.
    """
    try:
        document = _DECODER.decode(data)
    except msgspec.ValidationError as error:
        raise IrContractError(IrErrorCode.INVALID_SCHEMA, str(error)) from error
    validate_ir(document)
    if require_canonical and encode_ir(document) != data:
        raise IrContractError(IrErrorCode.NON_CANONICAL, "document is not canonical JSON")
    return document


def encode_json_schema() -> bytes:
    """Return the generated JSON Schema for this frozen document.

    Returns:
        UTF-8 JSON Schema bytes, indented, with one trailing newline.
    """
    schema = msgspec.json.schema(IrDocument)
    _order_nullable_unions(schema)
    return msgspec.json.format(msgspec.json.encode(schema), indent=2) + b"\n"


def _order_nullable_unions(node: object) -> None:
    """Put a null schema first inside each ``anyOf``.

    msgspec 0.19 emits ``null`` then ``$ref``. msgspec 0.22 emits ``$ref`` then ``null``.
    The checked-in schema keeps the null-first order.
    """
    if isinstance(node, dict):
        for value in node.values():
            _order_nullable_unions(value)
        options = node.get("anyOf")
        if isinstance(options, list):
            options.sort(key=_nullable_union_rank)
    elif isinstance(node, list):
        for item in node:
            _order_nullable_unions(item)


def _nullable_union_rank(option: object) -> int:
    return 0 if isinstance(option, dict) and len(option) == 1 and option.get("type") == "null" else 1
