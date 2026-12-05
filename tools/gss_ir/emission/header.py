"""Render characteristic value structs and public C function declarations."""

from __future__ import annotations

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
    if member.utf8_capacity or member.array:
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


def _uint128_include(item: _Characteristic) -> str:
    if any(member.value_kind == "BTSIG_VALUE_UINT128" for member in item.members):
        return '#include "btsig/types/uint128.h"\n'
    return ""


def _uuid_include(item: _Characteristic) -> str:
    if any(member.value_kind == "BTSIG_VALUE_UUID" for member in item.members):
        return '#include "btsig/types/uuid.h"\n'
    return ""


def _shared_enum_include(item: _Characteristic) -> str:
    if any(member.enum_shared for member in item.members):
        return '#include "btsig/enumerations.h"\n\n'
    return ""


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
        f"{_uuid_include(item)}{_uint128_include(item)}\n"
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
