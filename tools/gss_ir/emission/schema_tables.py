"""Render compact schema tables and one C translation unit for an IR document."""

from __future__ import annotations

from dataclasses import dataclass

from tools.gss_ir.normalise.wire_type import implicit_raw_domain, integer_domain
from tools.gss_ir.v1 import IR_VERSION, SUBBYTE_WIDTHS, Presence, ValueSet, WireType

from .encode_api import schema_has_sentinels, sentinel_encode_needs_value
from .model import EmitError, _Characteristic, _Member
from .text import _banner, _c_string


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


def _wire_token(wire: WireType) -> str:
    if wire in SUBBYTE_WIDTHS:
        return f"BTSIG_WIRE_PACKED_UINT({SUBBYTE_WIDTHS[wire]})"
    if wire is WireType.ATTACHED_CHARACTERISTIC:
        return "BTSIG_WIRE_ATTACHED"
    return f"BTSIG_WIRE_{wire.value.upper()}"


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
        ``uint128`` has no int64 domain; the codec copies its 16 octets.
    """
    if wire is WireType.UINT128:
        return (0, 0)
    domain = (0, (1 << bit_width) - 1) if bit_width else integer_domain(wire) or implicit_raw_domain(wire) or (0, 0)
    return (domain[0], min(domain[1], INT64_MAX))


def _flag_mask(member: _Member) -> int:
    if member.value_set is not ValueSet.FLAGS or member.array is not None:
        return 0
    return sum(enumerator.value for enumerator in member.enumerators)


def _field_concerns(member: _Member, layout: _TableLayout, index: int) -> list[tuple[str, str]]:
    """Each concern a row stores as ``(name, macro arguments)``, in the order of ``btsig_concern`` in descriptor.h."""
    concerns: list[tuple[str, str]] = []
    if member.wire is not WireType.UINT128:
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
    if member.array:
        array = member.array
        concerns.append(("ARRAY", f"{array.minimum}, {array.capacity}, {int(array.count_prefixed)}"))
    if member.presence_codes:
        mask = 0
        for code in member.presence_codes:
            mask |= 1 << code
        concerns.append(("PRESENCE_CODES", f"0x{mask:X}"))
    return concerns


def concern_data_octets(name: str) -> int:
    """Octets of concern data a concern occupies; the C side is checked against this in ``test_concerns.py``."""
    sizes = {
        "RANGE": 16,
        "FLAGS_MASK": 8,
        "SCALE": 3,
        "UNIT": 2,
        "SENTINELS": 4,
        "ALLOWED": 4,
        "UTF8": 2,
        "SLICE": 2,
        "ARRAY": 5,
        "PRESENCE_CODES": 2,
    }
    return sizes[name]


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
                f"        .wire_type = {_wire_token(member.wire)},",
                f"        .presence = {_presence_literal(member.presence)},",
                *(() if not member.rfu else ("        .rfu = 1,",)),
                "    },",
            ]
        )
        data_offset += sum(concern_data_octets(name) for name, _ in concerns)
    if data_offset > _MAX_CONCERN_DATA_OCTETS:
        raise EmitError(f"{item.name}: concern data does not fit a 16-bit offset")
    return data_lines, row_lines, data_offset


def _presence_literal(presence: Presence | None) -> str:
    if presence is None or presence.codes:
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
    advertising = item.ad_type is not None
    assigned = item.ad_type if advertising else item.uuid
    assert assigned is not None
    descriptor_type = (
        "btsig_schema_descriptor" if advertising or item.remainder or item.gatt else "btsig_characteristic_descriptor"
    )
    linkage = "static "
    return [
        f"{linkage}const {descriptor_type} {item.name}_descriptor = {{",
        "    .tables = {",
        f"        .text = {item.name}_text,",
        f"        .sentinels = {sentinels},",
        f"        .allowed = {allowed},",
        f"        .fields = {item.name}_fields,",
        f"        .concern_data = {item.name + '_concern_data' if concern_data_size else 'NULL'},",
        "    },",
        "    .identity = {",
        f"        .{'ad_type' if advertising else 'uuid'} = 0x{assigned:04X},",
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
        if member.c_enum_type and member.array is None:
            stored = member.c_enum_type if member.c_enum_is_typedef else f"enum {member.c_enum_type}"
            lines.append(f'_Static_assert(sizeof({stored}) == {member.size}, "enumeration width");')
    return lines


def _wrapper_lines(item: _Characteristic) -> list[str]:
    struct_name = item.c_struct
    advertising = item.ad_type is not None
    prefix = "btsig_ad_" if advertising else "btsig_"
    decode = f"{prefix}decode_{item.name}"
    encode = f"{prefix}encode_{item.name}"
    sentinel_encode = f"{prefix}encode_sentinel_{item.name}"
    descriptor = f"&{item.name}_descriptor"
    lines = [
        f"btsig_error {decode}(",
        "    btsig_bytes input,",
        "    const btsig_context* context,",
        f"    {struct_name}* value) {{",
        f"    return btsig_codec_decode({descriptor}, input, context, value, sizeof(*value));",
        "}",
        "",
        f"btsig_error {encode}(",
        f"    const {struct_name}* value,",
        *(
            ["    const btsig_context* context,", "    uint8_t* out,", "    size_t out_size,", "    size_t* written) {"]
            if item.gatt and any(member.wire is WireType.ATTACHED_CHARACTERISTIC for member in item.members)
            else ["    uint8_t* out,", "    size_t out_size,", "    size_t* written) {"]
        ),
        (
            "    return btsig_codec_encode_with_context("
            f"{descriptor}, context, value, sizeof(*value), out, out_size, written);"
            if item.gatt and any(member.wire is WireType.ATTACHED_CHARACTERISTIC for member in item.members)
            else f"    return btsig_codec_encode({descriptor}, value, sizeof(*value), out, out_size, written);"
        ),
        "}",
        "",
    ]
    if item.gatt:
        lines.extend(
            [
                f"const btsig_schema_descriptor* btsig_gatt_descriptor_{item.name}(void) {{",
                f"    return &{item.name}_descriptor;",
                "}",
                "",
            ]
        )
    elif item.remainder:
        lines.extend(
            [
                f"const btsig_schema_descriptor* btsig_service_data_remainder_descriptor_{item.name}(void) {{",
                f"    return &{item.name}_descriptor;",
                "}",
                "",
            ]
        )
    elif not advertising:
        lines.extend(
            [
                f"const btsig_characteristic_descriptor* btsig_characteristic_descriptor_{item.name}(void) {{",
                f"    return &{item.name}_descriptor;",
                "}",
                "",
            ]
        )
    if schema_has_sentinels(item):
        if sentinel_encode_needs_value(item):
            lines.extend(
                [
                    f"btsig_error {sentinel_encode}(",
                    "    btsig_status status,",
                    f"    const {struct_name}* value,",
                    "    uint8_t* out,",
                    "    size_t out_size,",
                    "    size_t* written) {",
                    "    return btsig_codec_encode_sentinel(",
                    f"        {descriptor}, status, value, sizeof(*value), out, out_size, written);",
                    "}",
                    "",
                ]
            )
        else:
            lines.extend(
                [
                    f"btsig_error {sentinel_encode}(",
                    "    btsig_status status,",
                    "    uint8_t* out,",
                    "    size_t out_size,",
                    "    size_t* written) {",
                    "    return btsig_codec_encode_sentinel(",
                    f"        {descriptor}, status, NULL, 0, out, out_size, written);",
                    "}",
                    "",
                ]
            )
    if advertising:
        lines.extend(
            [
                f"const btsig_schema_descriptor* btsig_ad_descriptor_{item.name}(void) {{",
                f"    return &{item.name}_descriptor;",
                "}",
                "",
            ]
        )
    return lines


def _translation_unit(item: _Characteristic, command: str) -> str:
    if item.ad_type is not None:
        include_root = "btsig/ad/"
    elif item.remainder:
        include_root = "btsig/service_data/"
    elif item.gatt:
        include_root = "btsig/descriptors/"
    else:
        include_root = "btsig/"
    body = [
        _banner(command).rstrip("\n"),
        "",
        f'#include "{include_root}{item.name}.h"',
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
