"""Emit C characteristic sources from IR.

Generated decode and encode functions call ``btsig_codec_decode`` and ``btsig_codec_encode``.
Those handwritten functions own the argument checks and the shared formula
``raw * coefficient * 10^decimal_exponent * 2^binary_exponent``
(GSS ``M``, ``d``, and ``b``). This module stores the three integers in the
descriptor and does not evaluate them.

The handwritten headers this output includes, which this task does not create:

- ``btsig/types/status.h``: ``btsig_bytes``, ``btsig_error``, ``btsig_context``, ``btsig_status``.
- ``btsig/schema/descriptor.h``: ``BTSIG_SCHEMA_VERSION``, ``btsig_wire_type`` and ``btsig_sentinel_meaning``
  enumerators, ``btsig_sentinel``, ``btsig_field_descriptor`` (one struct per concern: limits, member, wire,
  scale, text) and ``btsig_characteristic_descriptor`` (tables and identity).
- ``btsig/codec/codec.h``: ``btsig_codec_decode`` and ``btsig_codec_encode``. The scalar ``M``, ``d``, ``b``
  transform stays in the codec.

``btsig_value_kind`` enumerators used here are ``BTSIG_VALUE_UINT8``, ``BTSIG_VALUE_UINT16``,
``BTSIG_VALUE_UINT32``, ``BTSIG_VALUE_UINT64``, ``BTSIG_VALUE_SINT8``, ``BTSIG_VALUE_SINT16``,
``BTSIG_VALUE_SINT32``, ``BTSIG_VALUE_DOUBLE``, and ``BTSIG_VALUE_UTF8``. A ``double`` member is
the scaled quantity. An integer member is the raw value. A UTF-8 member is one counted value,
``uint16_t size`` followed by ``uint8_t data[capacity]``. The codec chooses which one from the value kind.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from dataclasses import dataclass, replace
from pathlib import Path

from tools.gss_ir.enum_types import EnumerationTypeError, assign_enumeration_names
from tools.gss_ir.normalise.utf8 import ATT_MAX_VALUE_OCTETS
from tools.gss_ir.normalise.wire_type import implicit_raw_domain, integer_domain
from tools.gss_ir.v1 import (
    IR_VERSION,
    Enumerator,
    IrContractError,
    IrDocument,
    Presence,
    ScalarField,
    Sentinel,
    UnitRef,
    ValueSet,
    WireType,
    decode_ir,
)

_INTEGER_LAYOUT: dict[WireType, tuple[str, int, int, str]] = {
    WireType.UINT8: ("uint8_t", 1, 1, "BTSIG_VALUE_UINT8"),
    WireType.UINT16: ("uint16_t", 2, 2, "BTSIG_VALUE_UINT16"),
    WireType.UINT24: ("uint32_t", 4, 4, "BTSIG_VALUE_UINT32"),
    WireType.UINT32: ("uint32_t", 4, 4, "BTSIG_VALUE_UINT32"),
    WireType.UINT48: ("uint64_t", 8, 8, "BTSIG_VALUE_UINT64"),
    WireType.UINT64: ("uint64_t", 8, 8, "BTSIG_VALUE_UINT64"),
    WireType.SINT8: ("int8_t", 1, 1, "BTSIG_VALUE_SINT8"),
    WireType.SINT16: ("int16_t", 2, 2, "BTSIG_VALUE_SINT16"),
    WireType.SINT24: ("int32_t", 4, 4, "BTSIG_VALUE_SINT32"),
    WireType.SINT32: ("int32_t", 4, 4, "BTSIG_VALUE_SINT32"),
    WireType.BOOLEAN8: ("uint8_t", 1, 1, "BTSIG_VALUE_UINT8"),
    WireType.BOOLEAN16: ("uint16_t", 2, 2, "BTSIG_VALUE_UINT16"),
    WireType.BOOLEAN24: ("uint32_t", 4, 4, "BTSIG_VALUE_UINT32"),
    WireType.BOOLEAN32: ("uint32_t", 4, 4, "BTSIG_VALUE_UINT32"),
    WireType.UINT1: ("uint8_t", 1, 1, "BTSIG_VALUE_UINT8"),
    WireType.UINT2: ("uint8_t", 1, 1, "BTSIG_VALUE_UINT8"),
}
_REAL_WIRE = frozenset({WireType.MEDFLOAT16, WireType.MEDFLOAT32, WireType.FLOAT32})
_SCALED_LAYOUT = ("double", 8, 8, "BTSIG_VALUE_DOUBLE")
# btsig_uuid is a 4-octet kind and a 16-octet union (btsig/types/uuid.h).
_UUID_SIZE = 20
_UUID_ALIGN = 4
_INT32_MIN = -(2**31)
_INT32_MAX = 2**31 - 1
_UINT32_MAX = 2**32 - 1
_UNSIGNED_INT_BITS = 32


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
    cpp_type: str = ""
    c_enum_type: str = ""
    c_enum_is_typedef: bool = False
    enumerators: tuple[Enumerator, ...] = ()
    value_set: ValueSet | None = None
    enum_shared: bool = False
    bit_offset: int = 0
    bit_width: int = 0
    presence: Presence | None = None
    # The second variant of a pair stores into the first variant's member.
    shares_member: bool = False


@dataclass(frozen=True, kw_only=True)
class _Characteristic:
    name: str
    pascal_name: str
    identifier: str
    description: str
    uuid: int
    c_struct: str
    size: int
    unit: str | None
    members: tuple[_Member, ...]


def _format_sources(paths: list[Path], style_file: Path) -> None:
    """Format generated sources with the btsig clang-format configuration.

    Raises:
        EmitError: If ``clang-format-18`` is missing or exits with an error.
    """
    formatter = shutil.which("clang-format-18")
    if formatter is None:
        raise EmitError("clang-format-18 is required to format generated sources")
    if not style_file.is_file():
        raise EmitError(f"clang-format style is missing: {style_file}")
    try:
        subprocess.run(
            [formatter, f"--style=file:{style_file}", "-i", *[str(path) for path in paths]],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        detail = str(error)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            detail = error.stderr.strip()
        raise EmitError(f"clang-format failed: {detail}") from error


def repository_root() -> Path:
    """Return the repository root that contains this file.

    Returns:
        Absolute repository path.
    """
    return Path(__file__).resolve().parents[2]


def _load_blacklist(path: Path) -> frozenset[str]:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise EmitError(f"blacklist is not readable JSON: {error}") from error
    if not isinstance(loaded, list) or not all(isinstance(item, str) for item in loaded):
        raise EmitError("blacklist must be a JSON array of identifiers")
    return frozenset(loaded)


def _short_name(identifier: str) -> str:
    # A dotted SIG group such as ``gap.`` joins with ``_``, as enumeration type names already do.
    return identifier.removeprefix("org.bluetooth.characteristic.").replace("-", "_").replace(".", "_")


def _pascal(name: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in name.split("_") if part)


def _c_string(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _stored_utf8_bytes(capacity: int) -> int:
    raw = 2 + capacity
    return (raw + 1) // 2 * 2


def _c_member(member: _Member) -> str:
    if member.utf8_capacity:
        return (
            "    struct {\n"
            "        uint16_t size;\n"
            f"        uint8_t data[{member.utf8_capacity}];\n"
            f"    }} {member.name};"
        )
    return f"    {member.c_type} {member.name};"


def _snake_pascal(name: str) -> str:
    characters: list[str] = []
    for index, character in enumerate(name):
        if character.isupper() and index:
            characters.append("_")
        characters.append(character.lower())
    return "".join(characters)


def _enum_type(field_name: str, class_name: str) -> str:
    # The characteristic class already uses this PascalCase name.
    type_name = _pascal(field_name)
    if type_name == class_name:
        return f"{type_name}Value"
    return type_name


def _enumerator_expr(member: _Member, enumerator: Enumerator) -> str:
    if member.value_set is ValueSet.FLAGS:
        bit = enumerator.value.bit_length() - 1
        # `1U << 32` is undefined when unsigned int is 32 bits.
        if bit >= _UNSIGNED_INT_BITS:
            return f"1ULL << {bit}"
        return f"1U << {bit}"
    if enumerator.value >= 2**31:
        return f"{enumerator.value}U"
    return str(enumerator.value)


def _enum_storage(field: ScalarField) -> tuple[int, int, str]:
    """Member size, alignment, and codec value kind.

    A flags mask is unsigned so bit 31 stays a positive value. A closed code
    set stays signed when every code fits in int. The C enumeration is wider
    than the wire field. C11 gives an enum no underlying type, so the generated
    source asserts that sizeof the enum is 4. A mask that does not fit in int
    is a uint32_t or uint64_t typedef.
    """
    values = [item.value for item in field.enumerators]
    low = min(values)
    high = max(values)
    if field.value_set is ValueSet.FLAGS or low < _INT32_MIN or high > _INT32_MAX:
        if low < 0:
            raise EmitError(f"{field.name}: signed enumerators do not fit in int32")
        if high > _UINT32_MAX:
            return (8, 8, "BTSIG_VALUE_UINT64")
        return (4, 4, "BTSIG_VALUE_UINT32")
    return (4, 4, "BTSIG_VALUE_SINT32")


def _enum_names(documents: tuple[IrDocument, ...]) -> tuple[dict[tuple[str, str], str], frozenset[str]]:
    """Return each field's C enumeration name and the names reused by fields.

    Args:
        documents: IR documents being emitted together.

    Returns:
        Field map ``(identifier, field name)`` to C name, and the names defined once
        in ``enumerations.h``.

    Raises:
        EmitError: If two different tables resolve to one C name.
    """
    grouped: dict[tuple[str, tuple[tuple[str, int], ...]], list[tuple[str, str, str]]] = {}
    for document in documents:
        short = _short_name(document.identifier)
        for field in document.fields:
            if field.value_set is None:
                continue
            key = (field.value_set.value, tuple((item.name, item.value) for item in field.enumerators))
            candidate = f"btsig_{_snake_pascal(_enum_type(field.name, _pascal(short)))}"
            grouped.setdefault(key, []).append((document.identifier, field.name, candidate))
    reserved = {f"btsig_{_short_name(document.identifier)}" for document in documents}
    try:
        ordered = tuple((key, tuple(uses)) for key, uses in sorted(grouped.items(), key=lambda item: item[0]))
        names = assign_enumeration_names(ordered, reserved)
    except EnumerationTypeError as error:
        raise EmitError(error.detail) from error
    counts: dict[str, int] = {}
    for name in names.values():
        counts[name] = counts.get(name, 0) + 1
    shared = frozenset(name for name, count in counts.items() if count > 1)
    return names, shared


def _scalar_storage(field: ScalarField) -> tuple[str, int, int, str]:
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
        if field.wire_type is WireType.UTF8:
            # A characteristic that states no maximum still cannot exceed one attribute value.
            capacity = ATT_MAX_VALUE_OCTETS if field.utf8_capacity is None else field.utf8_capacity
            stored = _stored_utf8_bytes(capacity)
            offset = (offset + 1) // 2 * 2
            members.append(
                _Member(
                    name=field.name,
                    c_type="uint16_t",
                    size=stored,
                    align=2,
                    value_kind="BTSIG_VALUE_UTF8",
                    offset=offset,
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
                    cpp_type="uint16_t",
                )
            )
            offset += stored
            max_align = max(max_align, 2)
            continue
        if field.wire_type is WireType.GATT_UUID:
            offset = (offset + _UUID_ALIGN - 1) // _UUID_ALIGN * _UUID_ALIGN
            members.append(
                _Member(
                    name=field.name,
                    c_type="btsig_uuid",
                    size=_UUID_SIZE,
                    align=_UUID_ALIGN,
                    value_kind="BTSIG_VALUE_UUID",
                    offset=offset,
                    wire=field.wire_type,
                    coefficient=1,
                    decimal_exponent=0,
                    binary_exponent=0,
                    minimum=0,
                    maximum=0,
                    description=field.description,
                    unit=field.unit,
                    sentinels=field.sentinels,
                    cpp_type="btsig_uuid",
                )
            )
            offset += _UUID_SIZE
            max_align = max(max_align, _UUID_ALIGN)
            continue
        transform = field.transform
        c_type, size, align, kind = variant_storage.get(field.name, _scalar_storage(field))
        cpp_type = c_type if field.value_set is None else _enum_type(field.name, pascal_name)
        c_enum_type = "" if field.value_set is None else enum_names[(document.identifier, field.name)]
        c_enum_is_typedef = False
        enum_shared = c_enum_type in shared_enums
        # The enumeration is wider than the wire field. Flags use an unsigned width.
        if field.value_set is not None:
            size, align, kind = _enum_storage(field)
            # ISO C restricts enumerator values to int. A wider mask is a typedef.
            c_enum_is_typedef = any(item.value > _INT32_MAX for item in field.enumerators)
        first = placed.get(field.name)
        shares_member = first is not None
        if first is None:
            offset = (offset + align - 1) // align * align
        member_offset = offset if first is None else first.offset
        coefficient = 1 if transform is None else transform.coefficient
        decimal_exponent = 0 if transform is None else transform.decimal_exponent
        binary_exponent = 0 if transform is None else transform.binary_exponent
        members.append(
            _Member(
                name=field.name,
                c_type=c_type,
                size=size,
                align=align,
                value_kind=kind,
                offset=member_offset,
                wire=field.wire_type,
                coefficient=coefficient,
                decimal_exponent=decimal_exponent,
                binary_exponent=binary_exponent,
                minimum=field.minimum,
                maximum=field.maximum,
                description=field.description,
                unit=field.unit,
                sentinels=field.sentinels,
                utf8_capacity=0,
                cpp_type=cpp_type,
                c_enum_type=c_enum_type,
                c_enum_is_typedef=c_enum_is_typedef,
                enumerators=field.enumerators,
                value_set=field.value_set,
                enum_shared=enum_shared,
                bit_offset=field.bit_offset,
                bit_width=field.bit_width,
                presence=field.presence,
                shares_member=shares_member,
            )
        )
        if first is None:
            placed[field.name] = members[-1]
            offset += size
            max_align = max(max_align, align)
    members = _document_variants(members)
    total = (offset + max_align - 1) // max_align * max_align
    unit_ids = {member.unit.identifier if member.unit is not None else None for member in members}
    unit = unit_ids.pop() if len(unit_ids) == 1 else None
    return _Characteristic(
        name=short,
        pascal_name=pascal_name,
        identifier=document.identifier,
        description=document.description,
        uuid=document.uuid,
        c_struct=f"btsig_{short}",
        size=total,
        unit=unit,
        members=tuple(members),
    )


def _banner(command: str) -> str:
    return f"// Generated by `{command}`. Do not edit.\n"


def _doxygen_comment(description: str, *, indent: str = "", file_name: str | None = None) -> str:
    if not description and file_name is None:
        return ""
    lines = [f"{indent}/**"]
    if file_name is not None:
        lines.append(f"{indent} * @file {file_name}")
    if description:
        content = description.replace("\\", "\\\\").replace("@", r"\@").replace("*/", "*&#47;").splitlines()
        lines.append(f"{indent} * @brief {content[0]}")
        if len(content) > 1:
            lines.append(f"{indent} *")
        lines.extend(f"{indent} * {line}" for line in content[1:])
    lines.append(f"{indent} */")
    return "\n".join(lines)


def _guard(name: str, suffix: str) -> str:
    return f"BTSIG_{name.upper()}_{suffix}"


def _c_struct_member(member: _Member) -> str:
    if member.utf8_capacity:
        declaration = _c_member(member)
    elif member.c_enum_type:
        if member.c_enum_is_typedef:
            declaration = f"    {member.c_enum_type} {member.name};"
        else:
            declaration = f"    enum {member.c_enum_type} {member.name};"
    else:
        declaration = f"    {member.c_type} {member.name};"
    comment = _doxygen_comment(member.description, indent="    ")
    return f"{comment}\n{declaration}" if comment else declaration


def _c_constant(member: _Member, enumerator: Enumerator) -> str:
    name = f"{member.c_enum_type.upper()}_{enumerator.name.upper()}"
    if member.c_enum_is_typedef:
        return f"static const {member.c_enum_type} {name} = {_enumerator_expr(member, enumerator)};"
    return f"    {name} = {_enumerator_expr(member, enumerator)},"


def _c_enumerations(members: tuple[_Member, ...], *, include_shared: bool) -> str:
    blocks: list[str] = []
    for member in members:
        if not member.c_enum_type:
            continue
        if member.enum_shared != include_shared:
            continue
        if member.c_enum_is_typedef:
            width = "uint64_t" if member.value_kind == "BTSIG_VALUE_UINT64" else "uint32_t"
            constants = "\n".join(_c_constant(member, enumerator) for enumerator in member.enumerators)
            blocks.append(f"typedef {width} {member.c_enum_type};\n{constants}\n")
            continue
        constants = "\n".join(_c_constant(member, enumerator) for enumerator in member.enumerators)
        blocks.append(f"enum {member.c_enum_type} {{\n{constants}\n}};\n")
    if not blocks:
        return ""
    return "\n".join(blocks) + "\n"


def _uuid_include(item: _Characteristic) -> str:
    if any(member.value_kind == "BTSIG_VALUE_UUID" for member in item.members):
        return '#include "btsig/types/uuid.h"\n'
    return ""


def _shared_enum_include(item: _Characteristic) -> str:
    if any(member.enum_shared for member in item.members):
        return '#include "btsig/enumerations.h"\n\n'
    return ""


def _shared_enum_header(members: tuple[_Member, ...], command: str) -> str:
    body = _c_enumerations(members, include_shared=True)
    return (
        f"{_banner(command)}"
        "#ifndef BTSIG_ENUMERATIONS_H\n"
        "#define BTSIG_ENUMERATIONS_H\n\n"
        "#include <stdint.h>\n\n"
        f"{body}"
        "#endif // BTSIG_ENUMERATIONS_H\n"
    )


def _shared_enum_source(members: tuple[_Member, ...], command: str) -> str:
    lines = [_banner(command).rstrip("\n"), "", '#include "btsig/enumerations.h"', ""]
    for member in members:
        stored = member.c_enum_type if member.c_enum_is_typedef else f"enum {member.c_enum_type}"
        lines.append(f'_Static_assert(sizeof({stored}) == {member.size}, "enumeration width");')
    lines.append("")
    return "\n".join(lines)


def _shared_enum_members(layouts: tuple[_Characteristic, ...]) -> tuple[_Member, ...]:
    seen: set[str] = set()
    members: list[_Member] = []
    for item in layouts:
        for member in item.members:
            if not member.enum_shared or member.c_enum_type in seen:
                continue
            seen.add(member.c_enum_type)
            members.append(member)
    return tuple(sorted(members, key=lambda member: member.c_enum_type))


def _c_header(item: _Characteristic, command: str) -> str:
    decode = f"btsig_decode_{item.name}"
    encode = f"btsig_encode_{item.name}"
    guard = _guard(item.name, "H")
    display_name = item.name.replace("_", " ")
    members = "\n".join(_c_struct_member(member) for member in item.members if not member.shares_member)
    file_comment = _doxygen_comment(item.description, file_name=f"{item.name}.h")
    struct_text = f"Value fields for the {display_name} characteristic."
    if any(member.presence is not None for member in item.members):
        struct_text += (
            " A member that the leading flags field marks absent is zero after decode and is not encoded."
            " Read the flags field to tell an absent member from a zero value."
        )
    struct_comment = _doxygen_comment(struct_text)
    decode_comment = f"""/**
 * @brief Decode {display_name} characteristic data.
 *
 * @param[in] input Characteristic data to decode.
 * @param[in] context Reserved; may be NULL.
 * @param[out] value Decoded value.
 *
 * @return @ref btsig_error with status @ref BTSIG_OK on success.
 */"""
    encode_comment = f"""/**
 * @brief Encode {display_name} characteristic data.
 *
 * @param[in] value Value to encode.
 * @param[out] out Buffer receiving characteristic data.
 * @param[in] out_size Buffer capacity in bytes.
 * @param[out] written Number of bytes written on success.
 *
 * @return @ref btsig_error with status @ref BTSIG_OK on success.
 *
 * @warning Discard the output on failure; it may be incomplete.
 */"""
    return (
        f"{_banner(command)}"
        f"{file_comment}\n"
        f"#ifndef {guard}\n"
        f"#define {guard}\n\n"
        '#include "btsig/types/status.h"\n'
        f"{_uuid_include(item)}\n"
        "#include <stddef.h>\n"
        "#include <stdint.h>\n\n"
        f"{_shared_enum_include(item)}"
        f"{_c_enumerations(item.members, include_shared=False)}"
        "#ifdef __cplusplus\n"
        'extern "C" {\n'
        "#endif\n\n"
        f"{struct_comment}\n"
        f"typedef struct {item.c_struct} {{\n"
        f"{members}\n"
        f"}} {item.c_struct};\n\n"
        f"{decode_comment}\n"
        f"btsig_error {decode}(\n"
        f"    btsig_bytes input, const btsig_context* context, {item.c_struct}* value);\n\n"
        f"{encode_comment}\n"
        f"btsig_error {encode}(\n"
        f"    const {item.c_struct}* value, uint8_t* out, size_t out_size, size_t* written);\n\n"
        "#ifdef __cplusplus\n"
        "}\n"
        "#endif\n\n"
        f"#endif // {guard}\n"
    )


@dataclass(frozen=True)
class _TableLayout:
    text_lines: tuple[str, ...]
    sentinel_lines: tuple[str, ...]
    allowed_lines: tuple[str, ...]
    name_offset: int
    id_offset: int
    unit_offset: int
    field_name_offsets: tuple[int, ...]
    sentinel_spans: tuple[tuple[int, int], ...]
    allowed_spans: tuple[tuple[int, int], ...]
    has_sentinels: bool
    has_allowed: bool


def _text_piece(value: str) -> str:
    return "    " + _c_string(value)[:-1] + '\\0"'


_NO_TEXT = 0xFFFF
INT64_MAX = (1 << 63) - 1
_MAX_TEXT_OFFSET = 0xFFFE


def _offset_token(offset: int) -> str:
    return "BTSIG_NO_TEXT" if offset == _NO_TEXT else str(offset)


def _append_text(chunks: list[str], value: str | None) -> int:
    if value is None:
        return _NO_TEXT
    offset = sum(len(chunk) + 1 for chunk in chunks)
    if offset > _MAX_TEXT_OFFSET:
        raise EmitError(f"characteristic text exceeds {_MAX_TEXT_OFFSET} bytes")
    chunks.append(value)
    return offset


def _table_layout(item: _Characteristic) -> _TableLayout:
    chunks: list[str] = []
    name_offset = _append_text(chunks, item.name)
    id_offset = _append_text(chunks, item.identifier)
    unit_offset = _append_text(chunks, item.unit)
    field_name_offsets: list[int] = []
    for member in item.members:
        field_name_offsets.append(_append_text(chunks, member.name))
    text_lines = (
        f"static const char {item.name}_text[] =",
        *(_text_piece(chunk) for chunk in chunks),
        ";",
        "",
    )

    sentinel_entries: list[str] = []
    sentinel_spans: list[tuple[int, int]] = []
    for member in item.members:
        if member.sentinels:
            sentinel_spans.append((len(sentinel_entries), len(member.sentinels)))
            sentinel_entries.extend(
                f"    {{{sentinel.raw_value}, BTSIG_SENTINEL_{sentinel.meaning.value.upper()}}},"
                for sentinel in member.sentinels
            )
        else:
            sentinel_spans.append((0, 0))
    if sentinel_entries:
        sentinel_lines: tuple[str, ...] = (
            f"static const btsig_sentinel {item.name}_sentinels[] = {{",
            *sentinel_entries,
            "};",
            "",
        )
    else:
        sentinel_lines = ()

    allowed_entries: list[str] = []
    allowed_spans: list[tuple[int, int]] = []
    for member in item.members:
        if member.value_set is ValueSet.ENUMERATION:
            allowed_spans.append((len(allowed_entries), len(member.enumerators)))
            allowed_entries.extend(f"    {enumerator.value}," for enumerator in member.enumerators)
        else:
            allowed_spans.append((0, 0))
    if allowed_entries:
        allowed_lines: tuple[str, ...] = (
            f"static const int64_t {item.name}_allowed[] = {{",
            *allowed_entries,
            "};",
            "",
        )
    else:
        allowed_lines = ()

    return _TableLayout(
        text_lines=text_lines,
        sentinel_lines=sentinel_lines,
        allowed_lines=allowed_lines,
        name_offset=name_offset,
        id_offset=id_offset,
        unit_offset=unit_offset,
        field_name_offsets=tuple(field_name_offsets),
        sentinel_spans=tuple(sentinel_spans),
        allowed_spans=tuple(allowed_spans),
        has_sentinels=bool(sentinel_entries),
        has_allowed=bool(allowed_entries),
    )


def _raw_limit_literal(minimum: int, maximum: int) -> tuple[str, str]:
    """Return C literals for a raw range.

    The codec holds a raw wire value in an int64_t, and the wire reader rejects a uint64 above
    INT64_MAX. A maximum above INT64_MAX (the full uint64 domain) is therefore emitted as INT64_MAX.
    """
    return str(minimum), "INT64_MAX" if maximum > INT64_MAX else str(maximum)


_MAX_CONCERN_DATA_OCTETS = 0xFFFF


def wire_domain(wire: WireType, bit_width: int = 0) -> tuple[int, int]:
    """Return the raw domain a row accepts when it stores no range.

    The codec computes the same domain in ``codec_wire_domain`` (``btsig/modules/codec/src/field.c``).

    Args:
        wire: The row's wire type.
        bit_width: Slice width, or zero when the row is its own wire value.

    Returns:
        Inclusive raw minimum and maximum, with a uint64 maximum clamped to ``INT64_MAX``.
    """
    domain = (0, (1 << bit_width) - 1) if bit_width else integer_domain(wire) or implicit_raw_domain(wire) or (0, 0)
    return (domain[0], min(domain[1], INT64_MAX))


def _flag_mask(member: _Member) -> int:
    if member.value_set is not ValueSet.FLAGS:
        return 0
    return sum(enumerator.value for enumerator in member.enumerators)


def _field_concerns(member: _Member, layout: _TableLayout, index: int) -> list[tuple[str, str]]:
    """Each concern a row stores as ``(name, macro arguments)``, in the order of ``btsig_concern`` in descriptor.h."""
    concerns: list[tuple[str, str]] = []
    limits = (member.minimum, min(member.maximum, INT64_MAX))
    if limits != wire_domain(member.wire, member.bit_width):
        concerns.append(("RANGE", f"{limits[0]}, {limits[1]}"))
    if mask := _flag_mask(member):
        concerns.append(("FLAGS_MASK", f"0x{mask:X}"))
    scale = (member.coefficient, member.decimal_exponent, member.binary_exponent)
    if scale != (1, 0, 0):
        concerns.append(("SCALE", ", ".join(str(value) for value in scale)))
    if member.unit is not None:
        concerns.append(("UNIT", f"0x{member.unit.uuid:04X}"))
    for name, (table_offset, count) in (
        ("SENTINELS", layout.sentinel_spans[index]),
        ("ALLOWED", layout.allowed_spans[index]),
    ):
        if count:
            concerns.append((name, f"{table_offset}, {count}"))
    if member.utf8_capacity:
        concerns.append(("UTF8", str(member.utf8_capacity)))
    if member.bit_width:
        concerns.append(("SLICE", f"{member.bit_offset}, {member.bit_width}"))
    return concerns


def concern_data_octets(name: str) -> int:
    """Octets of concern data a concern occupies; the C side is checked against this in ``test_concerns.py``."""
    return {"RANGE": 16, "FLAGS_MASK": 8, "SCALE": 3, "UNIT": 2, "SENTINELS": 4, "ALLOWED": 4, "UTF8": 2, "SLICE": 2}[
        name
    ]


def _concern_data_and_rows(item: _Characteristic, layout: _TableLayout) -> tuple[list[str], list[str], int]:
    """The concern data lines, the row lines and the concern data size in octets."""
    data_lines: list[str] = []
    row_lines: list[str] = []
    data_offset = 0
    for index, member in enumerate(item.members):
        concerns = _field_concerns(member, layout, index)
        if concerns:
            data_lines.append(f"    // {member.name}")
            data_lines.extend(f"    BTSIG_CONCERN_DATA_{name}({arguments})," for name, arguments in concerns)
        concern_expr = " | ".join(f"BTSIG_CONCERN_{name}" for name, _ in concerns) or "0"
        row_lines.extend(
            [
                "    {",
                f"        .name_offset = {_offset_token(layout.field_name_offsets[index])},",
                f"        .member_offset = offsetof({item.c_struct}, {member.name}),",
                f"        .concern_data_offset = {data_offset},",
                f"        .concerns = {concern_expr},",
                f"        .member_kind = {member.value_kind},",
                f"        .wire_type = BTSIG_WIRE_{member.wire.value.upper()},",
                f"        .presence = {_presence_literal(member.presence)},",
                "    },",
            ]
        )
        data_offset += sum(concern_data_octets(name) for name, _ in concerns)
    if data_offset > _MAX_CONCERN_DATA_OCTETS:
        raise EmitError(f"{item.name}: concern data does not fit a 16-bit offset")
    return data_lines, row_lines, data_offset


def _presence_literal(presence: Presence | None) -> str:
    if presence is None:
        return "BTSIG_PRESENT_ALWAYS"
    macro = "BTSIG_PRESENT_IF_SET" if presence.when_set else "BTSIG_PRESENT_IF_CLEAR"
    return f"{macro}({presence.bit})"


def _field_lines(item: _Characteristic, layout: _TableLayout) -> tuple[list[str], int]:
    data_lines, row_lines, size = _concern_data_and_rows(item, layout)
    lines: list[str] = []
    if size:
        lines.extend([f"static const uint8_t {item.name}_concern_data[] = {{", *data_lines, "};", ""])
    lines.extend([f"static const btsig_field_row {item.name}_fields[] = {{", *row_lines, "};", ""])
    return lines, size


def _descriptor_lines(item: _Characteristic, layout: _TableLayout, concern_data_size: int) -> list[str]:
    sentinels = f"{item.name}_sentinels" if layout.has_sentinels else "NULL"
    allowed = f"{item.name}_allowed" if layout.has_allowed else "NULL"
    unit_offset = _offset_token(layout.unit_offset)
    return [
        f"static const btsig_characteristic_descriptor {item.name}_descriptor = {{",
        "    .tables = {",
        f"        .text = {item.name}_text,",
        f"        .sentinels = {sentinels},",
        f"        .allowed = {allowed},",
        f"        .fields = {item.name}_fields,",
        f"        .concern_data = {item.name + '_concern_data' if concern_data_size else 'NULL'},",
        "    },",
        "    .identity = {",
        f"        .uuid = 0x{item.uuid:04X},",
        f"        .name_offset = {layout.name_offset},",
        f"        .id_offset = {layout.id_offset},",
        f"        .unit_offset = {unit_offset},",
        "    },",
        "    .layout = {",
        f"        .size = sizeof({item.c_struct}),",
        f"        .field_count = {len(item.members)},",
        f"        .concern_data_size = {concern_data_size},",
        "    },",
        "};",
        "",
    ]


def _assert_lines(item: _Characteristic) -> list[str]:
    lines = [
        f'_Static_assert(BTSIG_SCHEMA_VERSION == {IR_VERSION}, "schema version");',
        f'_Static_assert(sizeof({item.c_struct}) == {item.size}, "characteristic size");',
    ]
    for member in item.members:
        if member.shares_member:
            continue
        lines.append(f'_Static_assert(offsetof({item.c_struct}, {member.name}) == {member.offset}, "member offset");')
        if member.c_enum_type:
            stored = member.c_enum_type if member.c_enum_is_typedef else f"enum {member.c_enum_type}"
            lines.append(f'_Static_assert(sizeof({stored}) == {member.size}, "enumeration width");')
    return lines


def _wrapper_lines(item: _Characteristic) -> list[str]:
    struct_name = item.c_struct
    decode = f"btsig_decode_{item.name}"
    encode = f"btsig_encode_{item.name}"
    descriptor = f"&{item.name}_descriptor"
    return [
        f"btsig_error {decode}(",
        "    btsig_bytes input,",
        "    const btsig_context* context,",
        f"    {struct_name}* value) {{",
        f"    return btsig_codec_decode({descriptor}, input, context, value, sizeof(*value));",
        "}",
        "",
        f"btsig_error {encode}(",
        f"    const {struct_name}* value,",
        "    uint8_t* out,",
        "    size_t out_size,",
        "    size_t* written) {",
        f"    return btsig_codec_encode({descriptor}, value, sizeof(*value), out, out_size, written);",
        "}",
        "",
    ]


def _translation_unit(item: _Characteristic, command: str) -> str:
    body = [
        _banner(command).rstrip("\n"),
        "",
        f'#include "btsig/{item.name}.h"',
        "",
        '#include "btsig/codec/codec.h"',
        "",
        "#include <stddef.h>",
        "",
    ]
    layout = _table_layout(item)
    body.extend(layout.text_lines)
    body.extend(layout.sentinel_lines)
    body.extend(layout.allowed_lines)
    field_lines, concern_data_size = _field_lines(item, layout)
    body.extend(field_lines)
    body.extend(_descriptor_lines(item, layout, concern_data_size))
    body.extend(_wrapper_lines(item))
    body.extend(_assert_lines(item))
    body.append("")
    return "\n".join(body)


def _read_documents(destination: Path, blocked: frozenset[str]) -> tuple[IrDocument, ...]:
    directory = destination / f"generated/ir/{IR_VERSION}"
    documents: list[IrDocument] = []
    for path in sorted(directory.glob("*.json")):
        if path.stem in blocked:
            continue
        try:
            data = path.read_bytes()
        except OSError as error:
            raise EmitError(f"missing IR for {path.stem}: {error}") from error
        try:
            document = decode_ir(data, require_canonical=True)
        except IrContractError as error:
            raise EmitError(f"IR for {path.stem} is not canonical schema version {IR_VERSION}: {error}") from error
        if document.identifier in blocked:
            continue
        documents.append(document)
    if not documents:
        raise EmitError("no generated IR to emit")
    versions = {document.schema_version for document in documents}
    if versions != {IR_VERSION}:
        raise EmitError("IR schema version does not match this emitter")
    return tuple(documents)


def emit_characteristics(
    characteristics_path: Path,
    *,
    root: Path | None = None,
    output_root: Path | None = None,
) -> dict[str, bytes]:
    """Emit one C characteristic API per generated IR document.

    Args:
        characteristics_path: JSON array of characteristic identifiers to skip.
        root: Repository root used to form the generator command.
        output_root: Directory that contains ``generated/ir`` and receives ``btsig/generated``.

    Returns:
        Output path relative to ``output_root`` mapped to file bytes.
        Each source is formatted with ``clang-format-18`` and ``btsig/.clang-format``.

    Raises:
        EmitError: If IR is missing, two characteristics share a UUID, or formatting fails.
    """
    repo = repository_root() if root is None else root
    destination = repo if output_root is None else output_root
    documents = _read_documents(destination, _load_blacklist(characteristics_path))
    enum_names, shared_enums = _enum_names(documents)
    layouts = tuple(_layout(document, enum_names, shared_enums) for document in documents)
    seen: set[int] = set()
    for item in layouts:
        if item.uuid in seen:
            raise EmitError(f"duplicate UUID 0x{item.uuid:04X}")
        seen.add(item.uuid)
    relative_list = characteristics_path.resolve().relative_to(repo.resolve()).as_posix()
    command = f"python -m tools.gss_ir.emit_cpp {relative_list}"
    files: dict[str, str] = {}
    for item in layouts:
        root_dir = f"btsig/generated/{item.name}"
        files[f"{root_dir}/include/btsig/{item.name}.h"] = _c_header(item, command)
        files[f"{root_dir}/src/{item.name}.c"] = _translation_unit(item, command)
    shared_members = _shared_enum_members(layouts)
    if shared_members:
        header = "btsig/generated/enumerations/include/btsig/enumerations.h"
        source = "btsig/generated/enumerations/src/enumerations.c"
        files[header] = _shared_enum_header(shared_members, command)
        files[source] = _shared_enum_source(shared_members, command)
    encoded = {path: text.encode("utf-8") for path, text in files.items()}
    # Every subdirectory of btsig/generated is emitted output; rebuild it so unsupported codecs leave nothing behind.
    generated_root = destination / "btsig/generated"
    if generated_root.is_dir():
        for stale_directory in (entry for entry in generated_root.iterdir() if entry.is_dir()):
            shutil.rmtree(stale_directory)
    written: list[Path] = []
    for relative, payload in encoded.items():
        output = destination / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(payload)
        written.append(output)
    _format_sources(written, repo / "btsig" / ".clang-format")
    return {relative: path.read_bytes() for relative, path in zip(encoded, written, strict=True)}


def main(argv: list[str] | None = None) -> int:
    """Emit every generated characteristic outside the blacklist.

    Args:
        argv: Command arguments, excluding the program name.

    Returns:
        Process status, ``0`` on success and ``1`` on an emit error.
    """
    parser = argparse.ArgumentParser(
        description="Emit C sources for every generated characteristic outside the blacklist."
    )
    parser.add_argument("characteristics", type=Path, help="JSON array of identifiers to skip")
    args = parser.parse_args(argv)
    try:
        emit_characteristics(args.characteristics)
    except EmitError as error:
        print(error.detail)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
