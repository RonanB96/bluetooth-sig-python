"""Render characteristic value structs and public C function declarations."""

from __future__ import annotations

from .encode_api import schema_has_sentinels, sentinel_encode_needs_value
from .enumerations import _c_enumerations
from .model import _Characteristic, _Member
from .text import _banner, _doxygen_comment, _guard


def _c_member(member: _Member) -> str:
    if member.array:
        return (
            "    struct {\n"
            "        uint16_t count;\n"
            f"        {member.c_type} data[{member.array.capacity}];\n"
            f"    }} {member.name};"
        )
    if member.utf8_capacity:
        return (
            "    struct {\n"
            "        uint16_t size;\n"
            f"        uint8_t data[{member.utf8_capacity}];\n"
            f"    }} {member.name};"
        )
    return f"    {member.c_type} {member.name};"


def _c_struct_member(member: _Member) -> str:
    if member.utf8_capacity or member.array or member.c_type == "btsig_scalar_value":
        declaration = _c_member(member)
        if member.c_type == "btsig_scalar_value":
            declaration = f"    btsig_scalar_value {member.name};"
    elif member.c_enum_type:
        if member.c_enum_is_typedef:
            declaration = f"    {member.c_enum_type} {member.name};"
        else:
            declaration = f"    enum {member.c_enum_type} {member.name};"
    else:
        declaration = f"    {member.c_type} {member.name};"
    comment = _doxygen_comment(member.description, indent="    ")
    return f"{comment}\n{declaration}" if comment else declaration


def _uint128_include(item: _Characteristic) -> str:
    if any(member.value_kind == "BTSIG_VALUE_UINT128" for member in item.members):
        return '#include "btsig/types/uint128.h"\n'
    return ""


def _uuid_include(item: _Characteristic) -> str:
    if any(member.value_kind == "BTSIG_VALUE_UUID" or member.uuid_kind is not None for member in item.members):
        return '#include "btsig/types/uuid.h"\n'
    return ""


def _shared_enum_include(item: _Characteristic) -> str:
    if not any(member.enum_shared for member in item.members):
        return ""
    if item.remainder:
        return '#include "btsig/service_data/enumerations.h"\n\n'
    if item.gatt:
        return '#include "btsig/descriptors/enumerations.h"\n\n'
    return '#include "btsig/enumerations.h"\n\n'


def _ad_named_bit_api(item: _Characteristic) -> str:
    if item.ad_type is None:
        return ""
    named_bits = [member for member in item.members if member.array and member.value_set and member.enumerators]
    if not named_bits:
        return ""
    blocks: list[str] = []
    for member in named_bits:
        prefix = f"BTSIG_AD_{item.name.upper()}_"
        masks = "\n".join(
            f"#define {prefix}{enumerator.name.upper()} (1U << {enumerator.value.bit_length() - 1})"
            for enumerator in member.enumerators
        )
        indexes = "\n".join(
            f"#define {prefix}{enumerator.name.upper()}_BIT {enumerator.value.bit_length() - 1}U"
            for enumerator in member.enumerators
        )
        function = (
            "/**\n"
            f" * @brief Test a counted {item.name.replace('_', ' ')} bit by its zero-based index.\n"
            " *\n"
            " * Bits omitted because their octet is absent test false. Present extension bits remain accessible.\n"
            " */\n"
            f"static inline bool btsig_ad_{item.name}_test(const {item.c_struct}* value, size_t bit) {{\n"
            "    if (value == NULL) {\n"
            "        return false;\n"
            "    }\n"
            "    const size_t octet = bit / 8U;\n"
            f"    if (octet >= value->{member.name}.count) {{\n"
            "        return false;\n"
            "    }\n"
            f"    return (value->{member.name}.data[octet] & (uint8_t)(1U << (bit % 8U))) != 0;\n"
            "}"
        )
        blocks.append(f"{masks}\n{indexes}\n\n{function}")
    return "\n\n".join(blocks) + "\n\n"


def _c_header(item: _Characteristic, command: str) -> str:
    advertising = item.ad_type is not None
    remainder = item.remainder
    gatt = item.gatt
    attached = gatt and any(member.wire.value == "attached_characteristic" for member in item.members)
    prefix = "btsig_ad_" if advertising else "btsig_"
    decode = f"{prefix}decode_{item.name}"
    encode = f"{prefix}encode_{item.name}"
    descriptor = f"btsig_ad_descriptor_{item.name}"
    guard = _guard(f"ad_{item.name}" if advertising else item.name, "H")
    display_name = item.name.replace("_", " ")
    members = "\n".join(_c_struct_member(member) for member in item.members if not member.shares_member)
    file_comment = _doxygen_comment(item.description, file_name=f"{item.name}.h")
    if advertising:
        subject = "advertising data type"
        api_subject = "Advertising data"
    elif remainder:
        subject = "Service Data remainder"
        api_subject = "Service Data remainder"
    elif gatt:
        subject = "GATT descriptor"
        api_subject = "GATT descriptor"
    else:
        subject = "characteristic"
        api_subject = "Characteristic data"
    struct_text = f"Value fields for the {display_name} {subject}."
    if any(member.presence is not None for member in item.members):
        leader = "leading field" if gatt else "leading flags field"
        struct_text += (
            f" A member that the {leader} marks absent is zero after decode and is not encoded."
            f" Read the {leader} to tell an absent member from a zero value."
        )
    struct_comment = _doxygen_comment(struct_text)
    context_comment = (
        " * @param[in] context Attached characteristic when the layout follows that format; otherwise NULL.\n"
        if gatt
        else " * @param[in] context Reserved; may be NULL.\n"
    )
    decode_comment = f"""/**
 * @brief Decode {display_name} {subject} data.
 *
 * @param[in] input {api_subject} to decode.
{context_comment} * @param[out] value Decoded value. A single-field sentinel leaves this unchanged.
 * Compound decode stores each field schema value, including a declared special.
 *
 * @return @ref btsig_error with status @ref BTSIG_OK on success.
 */"""
    encode_context = (
        " * @param[in] context Attached characteristic when the layout follows that format.\n" if attached else ""
    )
    encode_comment = f"""/**
 * @brief Encode {display_name} {subject} data.
 *
 * @param[in] value Value to encode.
{encode_context} * @param[out] out Buffer receiving {api_subject.lower()}.
 * @param[in] out_size Buffer capacity in bytes.
 * @param[out] written Number of bytes written on success.
 *
 * @return @ref btsig_error with status @ref BTSIG_OK on success.
 *
 * @warning Discard the output on failure; it may be incomplete.
 */"""
    sentinel_encode = f"{prefix}encode_sentinel_{item.name}"
    sentinel_needs_value = sentinel_encode_needs_value(item)
    sentinel_value_param = " * @param[in] value Value to encode.\n" if sentinel_needs_value else ""
    sentinel_comment = f"""/**
 * @brief Encode a declared sentinel for {display_name} {subject} data.
 *
 * @param[in] status Sentinel status declared by the schema.
{sentinel_value_param} * @param[out] out Buffer receiving {api_subject.lower()}.
 * @param[in] out_size Buffer capacity in bytes.
 * @param[out] written Number of bytes written on success.
 *
 * @return @ref btsig_error with status @ref BTSIG_OK on success.
 *
 * @warning Discard the output on failure; it may be incomplete.
 */"""
    sentinel_args = (
        f"    btsig_status status, const {item.c_struct}* value, uint8_t* out, size_t out_size, size_t* written"
        if sentinel_needs_value
        else "    btsig_status status, uint8_t* out, size_t out_size, size_t* written"
    )
    sentinel_declaration = (
        f"{sentinel_comment}\nbtsig_error {sentinel_encode}(\n{sentinel_args});\n\n"
        if schema_has_sentinels(item)
        else ""
    )
    descriptor_declaration = ""
    if advertising:
        descriptor_declaration = (
            "/** @brief Return the schema descriptor for this advertising data type. */\n"
            f"const btsig_schema_descriptor* {descriptor}(void);\n\n"
        )
    descriptor_include = '#include "btsig/schema/descriptor.h"\n'
    if advertising:
        characteristic_descriptor = ""
    elif remainder:
        characteristic_descriptor = (
            "/** @brief Return the schema descriptor for this Service Data remainder. */\n"
            f"const btsig_schema_descriptor* btsig_service_data_remainder_descriptor_{item.name}(void);\n\n"
        )
    elif gatt:
        characteristic_descriptor = (
            "/** @brief Return the schema descriptor for this GATT descriptor. */\n"
            f"const btsig_schema_descriptor* btsig_gatt_descriptor_{item.name}(void);\n\n"
        )
    else:
        characteristic_descriptor = (
            "/** @brief Return the schema descriptor for this characteristic. */\n"
            f"const btsig_characteristic_descriptor* btsig_characteristic_descriptor_{item.name}(void);\n\n"
        )
    named_bit_api = _ad_named_bit_api(item)
    bool_include = "#include <stdbool.h>\n" if named_bit_api else ""
    uuid_include = '#include "btsig/types/uuid.h"\n' if remainder else _uuid_include(item)
    scalar_include = '#include "btsig/types/scalar.h"\n' if attached else ""
    if attached:
        encode_declaration = (
            f"btsig_error {encode}(\n"
            f"    const {item.c_struct}* value, const btsig_context* context, uint8_t* out, "
            "size_t out_size, size_t* written);\n\n"
        )
    else:
        encode_declaration = (
            f"btsig_error {encode}(\n"
            f"    const {item.c_struct}* value, uint8_t* out, size_t out_size, size_t* written);\n\n"
        )
    return (
        f"{_banner(command)}"
        f"{file_comment}\n"
        f"#ifndef {guard}\n"
        f"#define {guard}\n\n"
        '#include "btsig/types/status.h"\n'
        f"{descriptor_include}"
        f"{uuid_include}{scalar_include}{_uint128_include(item)}\n"
        f"{bool_include}"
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
        f"{named_bit_api}"
        f"{decode_comment}\n"
        f"btsig_error {decode}(\n"
        f"    btsig_bytes input, const btsig_context* context, {item.c_struct}* value);\n\n"
        f"{characteristic_descriptor}"
        f"{descriptor_declaration}"
        f"{encode_comment}\n"
        f"{encode_declaration}"
        f"{sentinel_declaration}"
        "#ifdef __cplusplus\n"
        "}\n"
        "#endif\n\n"
        f"#endif // {guard}\n"
    )
