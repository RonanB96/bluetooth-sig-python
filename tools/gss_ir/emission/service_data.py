"""Emit generated Service Data remainder codecs and the UUID mapping table."""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

from tools.gss_ir.service_data import ServiceDataRemainderSchema, normalise_service_data
from tools.gss_ir.sources import GssSourceError

from .descriptor import _translation_unit
from .enumerations import _shared_enum_header, _shared_enum_members, _shared_enum_source
from .formatting import format_c_sources
from .header import _c_header
from .layout import _layout
from .model import EmitError, _Characteristic, _Member
from .names import _enum_names
from .text import _banner, _guard


def _remainder_layouts(schemas: tuple[ServiceDataRemainderSchema, ...]) -> tuple[_Characteristic, ...]:
    documents = tuple(schema.document for schema in schemas)
    enum_names, shared_enums = _enum_names(documents)
    return tuple(replace(_layout(document, enum_names, shared_enums), remainder=True) for document in documents)


def _payload_header(item: _Characteristic, schema: ServiceDataRemainderSchema) -> str:
    payload = f"{item.c_struct}_payload"
    return f"""
/** Service Data payload for {schema.name}: the service UUID plus the remainder fields. */
typedef struct {payload} {{
    btsig_uuid16 service_uuid;
    {item.c_struct} remainder;
}} {payload};

/**
 * Decode a 16-bit Service Data value whose UUID is 0x{schema.uuid:04X}.
 *
 * The remainder after the UUID must match this mapping's remainder schema.
 */
btsig_error btsig_decode_{item.name}_payload(
    btsig_bytes input, const btsig_context* context, {payload}* value);

/**
 * Encode a 16-bit Service Data value as the service UUID plus the remainder fields.
 */
btsig_error btsig_encode_{item.name}_payload(
    const {payload}* value, uint8_t* out, size_t out_size, size_t* written);
"""


def _payload_source(item: _Characteristic, schema: ServiceDataRemainderSchema) -> str:
    payload = f"{item.c_struct}_payload"
    return f"""
btsig_error btsig_decode_{item.name}_payload(
    btsig_bytes input, const btsig_context* context, {payload}* value) {{
    btsig_error error = {{0}};
    if (value == NULL || (input.data == NULL && input.size != 0)) {{
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }}
    if (input.size < BTSIG_UUID16_OCTETS) {{
        return btsig_error_from_status(BTSIG_INSUFFICIENT_DATA);
    }}
    if (btsig_uuid16_read(input.data) != 0x{schema.uuid:04X}) {{
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }}
    error = btsig_decode_{item.name}(
        (btsig_bytes){{input.data + BTSIG_UUID16_OCTETS, input.size - BTSIG_UUID16_OCTETS}}, context,
        &value->remainder);
    if (error.status != BTSIG_OK) {{
        return error;
    }}
    value->service_uuid = 0x{schema.uuid:04X};
    return error;
}}

btsig_error btsig_encode_{item.name}_payload(
    const {payload}* value, uint8_t* out, size_t out_size, size_t* written) {{
    btsig_error error = {{0}};
    size_t remainder_written = 0;
    if (value == NULL || written == NULL || (out == NULL && out_size != 0)) {{
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }}
    if (value->service_uuid != 0x{schema.uuid:04X}) {{
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }}
    if (out_size < BTSIG_UUID16_OCTETS) {{
        return btsig_error_from_status(BTSIG_BUFFER_TOO_SMALL);
    }}
    error = btsig_encode_{item.name}(&value->remainder, out + BTSIG_UUID16_OCTETS, out_size - BTSIG_UUID16_OCTETS,
                                    &remainder_written);
    if (error.status != BTSIG_OK) {{
        return error;
    }}
    btsig_uuid16_write(value->service_uuid, out);
    *written = BTSIG_UUID16_OCTETS + remainder_written;
    return error;
}}
"""


def _unit_cmake(name: str) -> str:
    return (
        f'target_sources(btsig PRIVATE "${{CMAKE_CURRENT_SOURCE_DIR}}/src/{name}.c")\n'
        'target_include_directories(btsig PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")\n'
    )


def _root_cmake(items: tuple[_Characteristic, ...], *, enumerations: bool = False) -> str:
    lines = ['target_include_directories(btsig PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/include")']
    if enumerations:
        lines.append("add_subdirectory(enumerations)")
    lines.extend(f"add_subdirectory({item.name})" for item in items)
    lines.append('target_sources(btsig PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src/service_data.c")')
    return "\n".join(lines) + "\n"


def _enumerations_cmake() -> str:
    return (
        'target_sources(btsig PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src/enumerations.c")\n'
        'target_include_directories(btsig PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")\n'
    )


def _remainder_enumerations_header(members: tuple[_Member, ...], command: str) -> str:
    header = _shared_enum_header(members, command)
    return header.replace("BTSIG_ENUMERATIONS_H", "BTSIG_SERVICE_DATA_ENUMERATIONS_H")


def _remainder_enumerations_source(members: tuple[_Member, ...], command: str) -> str:
    source = _shared_enum_source(members, command)
    return source.replace('#include "btsig/enumerations.h"', '#include "btsig/service_data/enumerations.h"')


def _mapping_header(command: str) -> str:
    guard = _guard("service_data", "H")
    return f"""{_banner(command)}#ifndef {guard}
#define {guard}

#include "btsig/schema/descriptor.h"
#include "btsig/types/status.h"
#include "btsig/types/uuid.h"

#ifdef __cplusplus
extern "C" {{
#endif

/**
 * Return the remainder descriptor for a Service Data UUID, or @ref BTSIG_UNKNOWN_UUID
 * when retained text gives no complete remainder for that UUID.
 */
btsig_error btsig_service_data_remainder_descriptor(
    const btsig_uuid* uuid, const btsig_schema_descriptor** descriptor);

/**
 * Decode a Service Data remainder with the mapped schema for @p uuid.
 *
 * An unmapped UUID returns @ref BTSIG_UNKNOWN_UUID. A mapped remainder whose
 * length does not match the schema is rejected by the generated codec.
 */
btsig_error btsig_decode_service_data_remainder(
    const btsig_uuid* uuid, btsig_bytes remainder, const btsig_context* context, void* value, size_t value_size);

/**
 * Encode a Service Data remainder with the mapped schema for @p uuid.
 */
btsig_error btsig_encode_service_data_remainder(
    const btsig_uuid* uuid, const void* value, size_t value_size, uint8_t* out, size_t out_size, size_t* written);

#ifdef __cplusplus
}}
#endif

#endif // {guard}
"""


def _mapping_source(rows: tuple[tuple[ServiceDataRemainderSchema, _Characteristic], ...], command: str) -> str:
    includes = "\n".join(f'#include "btsig/service_data/{item.name}.h"' for _, item in rows)
    entries = "\n".join(
        f"    {{0x{schema.uuid:04X}, btsig_service_data_remainder_descriptor_{item.name}}}," for schema, item in rows
    )
    table = (
        f"static const service_data_remainder_row remainder_rows[] = {{\n{entries}\n    {{0, NULL}},\n}};"
        if rows
        else "static const service_data_remainder_row remainder_rows[] = {\n    {0, NULL},\n};"
    )
    return f"""{_banner(command)}#include "btsig/service_data/service_data.h"

#include "btsig/codec/codec.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

{includes}

typedef struct service_data_remainder_row {{
    uint16_t uuid;
    const btsig_schema_descriptor* (*descriptor)(void);
}} service_data_remainder_row;

{table}

static bool uuid_as_uuid16(const btsig_uuid* uuid, uint16_t* value) {{
    if (uuid->kind == BTSIG_UUID_KIND_16) {{
        *value = uuid->as.u16;
        return true;
    }}
    if (uuid->kind == BTSIG_UUID_KIND_32 && uuid->as.u32 <= UINT16_MAX) {{
        *value = (uint16_t)uuid->as.u32;
        return true;
    }}
    if (uuid->kind == BTSIG_UUID_KIND_128 && btsig_uuid128_on_base(uuid->as.u128)) {{
        *value = btsig_uuid16_read(uuid->as.u128 + BTSIG_BASE_UUID_16_OFFSET);
        return true;
    }}
    return false;
}}

btsig_error btsig_service_data_remainder_descriptor(
    const btsig_uuid* uuid, const btsig_schema_descriptor** descriptor) {{
    uint16_t value = 0;
    size_t low = 0;
    size_t high = (sizeof(remainder_rows) / sizeof(remainder_rows[0])) - 1U;
    if (uuid == NULL || descriptor == NULL) {{
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }}
    if (!uuid_as_uuid16(uuid, &value)) {{
        return btsig_error_from_status(BTSIG_UNKNOWN_UUID);
    }}
    while (low < high) {{
        const size_t middle = low + (high - low) / 2;
        if (remainder_rows[middle].uuid < value) {{
            low = middle + 1;
        }} else {{
            high = middle;
        }}
    }}
    if (low == ((sizeof(remainder_rows) / sizeof(remainder_rows[0])) - 1U) || remainder_rows[low].uuid != value) {{
        return btsig_error_from_status(BTSIG_UNKNOWN_UUID);
    }}
    *descriptor = remainder_rows[low].descriptor();
    return btsig_error_from_status(BTSIG_OK);
}}

btsig_error btsig_decode_service_data_remainder(
    const btsig_uuid* uuid, btsig_bytes remainder, const btsig_context* context, void* value, size_t value_size) {{
    const btsig_schema_descriptor* descriptor = NULL;
    btsig_error error = btsig_service_data_remainder_descriptor(uuid, &descriptor);
    if (error.status != BTSIG_OK) {{
        return error;
    }}
    return btsig_codec_decode(descriptor, remainder, context, value, value_size);
}}

btsig_error btsig_encode_service_data_remainder(
    const btsig_uuid* uuid, const void* value, size_t value_size, uint8_t* out, size_t out_size, size_t* written) {{
    const btsig_schema_descriptor* descriptor = NULL;
    btsig_error error = btsig_service_data_remainder_descriptor(uuid, &descriptor);
    if (error.status != BTSIG_OK) {{
        return error;
    }}
    return btsig_codec_encode(descriptor, value, value_size, out, out_size, written);
}}
"""


def emit_service_data(*, root: Path, output_root: Path, command: str) -> dict[str, bytes]:
    """Emit generated Service Data remainder codecs and the UUID mapping.

    Args:
        root: Repository root used to read remainder layouts and Assigned Numbers.
        output_root: Directory that receives ``btsig/generated/service_data``.
        command: Generator command recorded in the generated banner.

    Returns:
        Output path relative to ``output_root`` mapped to written bytes.

    Raises:
        EmitError: If a remainder layout cannot be normalised or formatting fails.
    """
    try:
        schemas = normalise_service_data(root)
        items = _remainder_layouts(schemas)
    except (GssSourceError, OSError) as error:
        detail = error.detail if isinstance(error, GssSourceError) else str(error)
        raise EmitError(f"Service Data: {detail}") from error
    except KeyError as error:
        raise EmitError(f"Service Data remainder layout cannot be emitted completely: {error}") from error
    relative_root = Path("btsig/generated/service_data")
    generated = output_root / relative_root
    if generated.is_dir():
        shutil.rmtree(generated)
    rows = tuple(zip(schemas, items, strict=True))
    files: dict[Path, str] = {
        relative_root / "include/btsig/service_data/service_data.h": _mapping_header(command),
        relative_root / "src/service_data.c": _mapping_source(rows, command),
        relative_root / "CMakeLists.txt": _root_cmake(items, enumerations=bool(_shared_enum_members(items))),
    }
    shared_members = _shared_enum_members(items)
    if shared_members:
        files[relative_root / "enumerations/include/btsig/service_data/enumerations.h"] = (
            _remainder_enumerations_header(shared_members, command)
        )
        files[relative_root / "enumerations/src/enumerations.c"] = _remainder_enumerations_source(
            shared_members, command
        )
        files[relative_root / "enumerations/CMakeLists.txt"] = _enumerations_cmake()
    for schema, item in rows:
        unit = relative_root / item.name
        header = _c_header(item, command)
        marker = "#ifdef __cplusplus\n}\n#endif\n"
        if marker not in header:
            raise EmitError(f"{item.name}: generated header is missing the C++ close")
        header = header.replace(marker, f"{_payload_header(item, schema)}\n{marker}", 1)
        source = _translation_unit(item, command) + _payload_source(item, schema)
        files[unit / f"include/btsig/service_data/{item.name}.h"] = header
        files[unit / f"src/{item.name}.c"] = source
        files[unit / "CMakeLists.txt"] = _unit_cmake(item.name)
    for relative, text in files.items():
        output = output_root / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    c_sources = [output_root / relative for relative in files if relative.suffix in {".c", ".h"}]
    if c_sources:
        format_c_sources(c_sources, root / "btsig" / ".clang-format")
    return {path.as_posix(): (output_root / path).read_bytes() for path in files}
