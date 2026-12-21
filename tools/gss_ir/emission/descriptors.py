"""Emit generated GATT descriptor codecs and the UUID mapping table."""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

from tools.gss_ir.v1 import DocumentKind, IrDocument

from .cmake import _descriptor_cmake
from .descriptor import _translation_unit
from .enumerations import _shared_enum_header, _shared_enum_members, _shared_enum_source
from .formatting import format_c_sources
from .header import _c_header
from .kconfig import _descriptor_kconfig, _descriptor_kconfig_index, _descriptor_kconfig_symbol
from .layout import _layout
from .model import EmitError, _Characteristic, _Member
from .names import _enum_names
from .text import _banner, _guard


def _descriptor_layouts(documents: tuple[IrDocument, ...]) -> tuple[_Characteristic, ...]:
    enum_names, shared_enums = _enum_names(documents)
    return tuple(replace(_layout(document, enum_names, shared_enums), gatt=True) for document in documents)


def _root_cmake(items: tuple[_Characteristic, ...], *, enumerations: bool = False) -> str:
    lines = [
        'target_include_directories(btsig PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/include")',
        "target_compile_definitions(btsig PRIVATE BTSIG_HOST_AUTOCONF=1)",
        "if(NOT ZEPHYR_BASE)",
        '    target_include_directories(btsig PRIVATE "${CMAKE_BINARY_DIR}/btsig")',
        "endif()",
    ]
    if enumerations:
        lines.append("add_subdirectory(enumerations)")
    lines.extend(f"add_subdirectory({item.name})" for item in items)
    lines.append('target_sources(btsig PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src/descriptors.c")')
    return "\n".join(lines) + "\n"


def _enumerations_cmake() -> str:
    return (
        'target_sources(btsig PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src/enumerations.c")\n'
        'target_include_directories(btsig PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")\n'
    )


def _enumerations_header(members: tuple[_Member, ...], command: str) -> str:
    header = _shared_enum_header(members, command)
    return header.replace("BTSIG_ENUMERATIONS_H", "BTSIG_DESCRIPTORS_ENUMERATIONS_H")


def _enumerations_source(members: tuple[_Member, ...], command: str) -> str:
    source = _shared_enum_source(members, command)
    return source.replace('#include "btsig/enumerations.h"', '#include "btsig/descriptors/enumerations.h"')


def _mapping_header(command: str) -> str:
    guard = _guard("descriptors", "H")
    return f"""{_banner(command)}#ifndef {guard}
#define {guard}

#include "btsig/schema/descriptor.h"
#include "btsig/types/status.h"
#include "btsig/types/uuid.h"

#ifdef __cplusplus
extern "C" {{
#endif

/**
 * Return the generated descriptor codec for a GATT descriptor UUID, or
 * @ref BTSIG_UNKNOWN_UUID when retained text gives no complete layout.
 */
btsig_error btsig_gatt_descriptor_by_uuid(
    const btsig_uuid* uuid, const btsig_schema_descriptor** descriptor);

/**
 * Decode a GATT descriptor value with the mapped schema for @p uuid.
 */
btsig_error btsig_decode_gatt_descriptor(
    const btsig_uuid* uuid, btsig_bytes input, const btsig_context* context, void* value, size_t value_size);

/**
 * Encode a GATT descriptor value with the mapped schema for @p uuid.
 */
btsig_error btsig_encode_gatt_descriptor(
    const btsig_uuid* uuid, const void* value, size_t value_size, const btsig_context* context, uint8_t* out,
    size_t out_size, size_t* written);

/**
 * Encode a declared sentinel with the mapped schema for @p uuid.
 */
btsig_error btsig_encode_gatt_descriptor_sentinel(
    const btsig_uuid* uuid, btsig_status status, const void* value, size_t value_size, const btsig_context* context,
    uint8_t* out, size_t out_size, size_t* written);

#ifdef __cplusplus
}}
#endif

#endif // {guard}
"""


def _mapping_source(items: tuple[_Characteristic, ...], command: str) -> str:
    include_lines: list[str] = []
    entry_lines: list[str] = []
    for item in items:
        symbol = _descriptor_kconfig_symbol(item.name)
        include_lines.append(f"#if !defined(BTSIG_HOST_AUTOCONF) || defined(CONFIG_{symbol})")
        include_lines.append(f'#include "btsig/descriptors/{item.name}.h"')
        include_lines.append("#endif")
        entry_lines.append(f"#if !defined(BTSIG_HOST_AUTOCONF) || defined(CONFIG_{symbol})")
        entry_lines.append(f"    {{0x{item.uuid:04X}, btsig_gatt_descriptor_{item.name}}},")
        entry_lines.append("#endif")
    includes = "\n".join(include_lines)
    entries = "\n".join(entry_lines)
    table = (
        f"static const gatt_descriptor_row descriptor_rows[] = {{\n{entries}\n    {{0, NULL}},\n}};"
        if items
        else "static const gatt_descriptor_row descriptor_rows[] = {\n    {0, NULL},\n};"
    )
    gated_includes = f"\n{includes}\n" if includes else "\n"
    return f"""{_banner(command)}#include "btsig/descriptors/descriptors.h"

#include "btsig/codec/codec.h"

#include <stddef.h>
#include <stdint.h>

#if defined(BTSIG_HOST_AUTOCONF) && !defined(__ZEPHYR__)
#include "autoconf.h"
#endif
{gated_includes}
typedef struct gatt_descriptor_row {{
    uint16_t uuid;
    const btsig_schema_descriptor* (*descriptor)(void);
}} gatt_descriptor_row;

{table}

btsig_error btsig_gatt_descriptor_by_uuid(
    const btsig_uuid* uuid, const btsig_schema_descriptor** descriptor) {{
    uint16_t value = 0;
    size_t low = 0;
    size_t high = (sizeof(descriptor_rows) / sizeof(descriptor_rows[0])) - 1U;
    if (uuid == NULL || descriptor == NULL) {{
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }}
    if (!btsig_uuid_as_uuid16(uuid, &value)) {{
        return btsig_error_from_status(BTSIG_UNKNOWN_UUID);
    }}
    while (low < high) {{
        const size_t middle = low + (high - low) / 2;
        if (descriptor_rows[middle].uuid < value) {{
            low = middle + 1;
        }} else {{
            high = middle;
        }}
    }}
    if (low == ((sizeof(descriptor_rows) / sizeof(descriptor_rows[0])) - 1U) || descriptor_rows[low].uuid != value) {{
        return btsig_error_from_status(BTSIG_UNKNOWN_UUID);
    }}
    *descriptor = descriptor_rows[low].descriptor();
    return btsig_error_from_status(BTSIG_OK);
}}

btsig_error btsig_decode_gatt_descriptor(
    const btsig_uuid* uuid, btsig_bytes input, const btsig_context* context, void* value, size_t value_size) {{
    const btsig_schema_descriptor* descriptor = NULL;
    btsig_error error = btsig_gatt_descriptor_by_uuid(uuid, &descriptor);
    if (error.status != BTSIG_OK) {{
        return error;
    }}
    return btsig_codec_decode(descriptor, input, context, value, value_size);
}}

btsig_error btsig_encode_gatt_descriptor(
    const btsig_uuid* uuid, const void* value, size_t value_size, const btsig_context* context, uint8_t* out,
    size_t out_size, size_t* written) {{
    const btsig_schema_descriptor* descriptor = NULL;
    btsig_error error = btsig_gatt_descriptor_by_uuid(uuid, &descriptor);
    if (error.status != BTSIG_OK) {{
        return error;
    }}
    return btsig_codec_encode_with_context(descriptor, context, value, value_size, out, out_size, written);
}}

btsig_error btsig_encode_gatt_descriptor_sentinel(
    const btsig_uuid* uuid, btsig_status status, const void* value, size_t value_size, const btsig_context* context,
    uint8_t* out, size_t out_size, size_t* written) {{
    const btsig_schema_descriptor* descriptor = NULL;
    btsig_error error = btsig_gatt_descriptor_by_uuid(uuid, &descriptor);
    if (error.status != BTSIG_OK) {{
        return error;
    }}
    return btsig_codec_encode_sentinel_with_context(
        descriptor, context, status, value, value_size, out, out_size, written);
}}
"""


def emit_descriptors(
    *,
    documents: tuple[IrDocument, ...],
    root: Path,
    output_root: Path,
    command: str,
) -> dict[str, bytes]:
    """Emit generated GATT descriptor codecs and the UUID mapping.

    Args:
        documents: Canonical GATT descriptor IR documents. Other kinds are ignored.
        root: Repository root used for clang-format style.
        output_root: Directory that receives ``btsig/generated/descriptors``.
        command: Generator command recorded in the generated banner.

    Returns:
        Output path relative to ``output_root`` mapped to written bytes.

    Raises:
        EmitError: If a descriptor layout cannot be emitted or formatting fails.
    """
    descriptors = tuple(
        sorted(
            (document for document in documents if document.kind is DocumentKind.GATT_DESCRIPTOR),
            key=lambda document: document.uuid or 0,
        )
    )
    seen: set[int] = set()
    for document in descriptors:
        if document.uuid is None:
            raise EmitError(f"{document.identifier} descriptor has no UUID")
        if document.uuid in seen:
            raise EmitError(f"duplicate GATT descriptor UUID 0x{document.uuid:04X}")
        seen.add(document.uuid)
    try:
        items = _descriptor_layouts(descriptors)
    except KeyError as error:
        raise EmitError(f"GATT descriptor layout cannot be emitted completely: {error}") from error
    relative_root = Path("btsig/generated/descriptors")
    generated = output_root / relative_root
    if generated.is_dir():
        shutil.rmtree(generated)
    files: dict[Path, str] = {
        relative_root / "include/btsig/descriptors/descriptors.h": _mapping_header(command),
        relative_root / "src/descriptors.c": _mapping_source(items, command),
        relative_root / "CMakeLists.txt": _root_cmake(items, enumerations=bool(_shared_enum_members(items))),
    }
    shared_members = _shared_enum_members(items)
    if shared_members:
        files[relative_root / "enumerations/include/btsig/descriptors/enumerations.h"] = _enumerations_header(
            shared_members, command
        )
        files[relative_root / "enumerations/src/enumerations.c"] = _enumerations_source(shared_members, command)
        files[relative_root / "enumerations/CMakeLists.txt"] = _enumerations_cmake()
    for item in items:
        unit = relative_root / item.name
        files[unit / f"include/btsig/descriptors/{item.name}.h"] = _c_header(item, command)
        files[unit / f"src/{item.name}.c"] = _translation_unit(item, command)
        files[unit / "Kconfig"] = _descriptor_kconfig(item)
        files[unit / "CMakeLists.txt"] = _descriptor_cmake(item.name)
    files[relative_root / "Kconfig"] = _descriptor_kconfig_index([item.name for item in items])
    index_path = output_root / "btsig/generated/Kconfig"
    if index_path.is_file():
        index_text = index_path.read_text(encoding="utf-8")
        descriptor_source = 'rsource "descriptors/Kconfig"\n'
        if descriptor_source not in index_text:
            if index_text and not index_text.endswith("\n"):
                index_text += "\n"
            index_path.write_text(index_text + descriptor_source, encoding="utf-8")
    for relative, text in files.items():
        output = output_root / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    c_sources = [output_root / relative for relative in files if relative.suffix in {".c", ".h"}]
    if c_sources:
        format_c_sources(c_sources, root / "btsig" / ".clang-format")
    return {path.as_posix(): (output_root / path).read_bytes() for path in files}
