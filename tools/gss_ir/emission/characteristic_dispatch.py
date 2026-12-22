"""Emit generated characteristic UUID dispatch tables and lookup."""

from __future__ import annotations

from .kconfig import _kconfig_symbol
from .model import _Characteristic
from .text import _banner


def _sorted_items(items: tuple[_Characteristic, ...]) -> tuple[_Characteristic, ...]:
    return tuple(sorted(items, key=lambda item: item.uuid or 0))


def _config_symbol(name: str) -> str:
    return f"CONFIG_{_kconfig_symbol(name)}"


def _descriptor_symbol(name: str) -> str:
    return f"{name}_descriptor"


def _guarded(name: str, body: str) -> str:
    symbol = _config_symbol(name)
    return f"#ifdef {symbol}\n{body}#endif"


def _externs(items: tuple[_Characteristic, ...]) -> str:
    blocks = [
        _guarded(item.name, f"extern const btsig_characteristic_descriptor {_descriptor_symbol(item.name)};\n")
        for item in items
    ]
    return "\n".join(blocks)


def _table_rows(items: tuple[_Characteristic, ...]) -> str:
    rows: list[str] = []
    for item in items:
        assert item.uuid is not None
        row = f"    {{0x{item.uuid:04X}, &{_descriptor_symbol(item.name)}}},\n"
        rows.append(_guarded(item.name, row))
    return "\n".join(rows)


def _header(command: str) -> str:
    return f"""{_banner(command)}#ifndef BTSIG_CHARACTERISTIC_DISPATCH_H
#define BTSIG_CHARACTERISTIC_DISPATCH_H

#include "btsig/schema/descriptor.h"
#include "btsig/types/status.h"
#include "btsig/types/uuid.h"

#ifdef __cplusplus
extern "C" {{
#endif

/**
 * Look up the generated characteristic descriptor for an assigned 16-bit UUID
 * or a SIG-base 128-bit expansion of that UUID. Unknown and non-SIG UUIDs
 * return @ref BTSIG_UNKNOWN_UUID. Named decode and encode functions remain.
 */
btsig_error btsig_characteristic_descriptor_for_uuid(const btsig_uuid* uuid,
                                                     const btsig_characteristic_descriptor** descriptor);

#ifdef __cplusplus
}}
#endif

#endif // BTSIG_CHARACTERISTIC_DISPATCH_H
"""


def _source(items: tuple[_Characteristic, ...], command: str) -> str:
    ordered = _sorted_items(items)
    return f"""{_banner(command)}#include "btsig/characteristic_dispatch/characteristic_dispatch.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct btsig_uuid_codec {{
    uint16_t uuid;
    const btsig_characteristic_descriptor* descriptor;
}} btsig_uuid_codec;

{_externs(ordered)}

static const btsig_uuid_codec codecs[] = {{
{_table_rows(ordered)}
    {{0, NULL}},
}};

enum {{
    btsig_codec_count = (sizeof(codecs) / sizeof(codecs[0])) - 1U,
}};

static bool uuid_assigned16(const btsig_uuid* uuid, uint16_t* assigned) {{
    const unsigned upper_shift = BTSIG_UUID16_OCTETS * BTSIG_UUID_OCTET_BITS;
    if (uuid->kind == BTSIG_UUID_KIND_16) {{
        *assigned = uuid->as.u16;
        return true;
    }}
    if (uuid->kind == BTSIG_UUID_KIND_32) {{
        if ((uuid->as.u32 >> upper_shift) != 0U) {{
            return false;
        }}
        *assigned = (uint16_t)uuid->as.u32;
        return true;
    }}
    if (uuid->kind != BTSIG_UUID_KIND_128 || !btsig_uuid128_on_base(uuid->as.u128)) {{
        return false;
    }}
    *assigned = btsig_uuid16_read(uuid->as.u128 + BTSIG_BASE_UUID_16_OFFSET);
    return true;
}}

static const btsig_characteristic_descriptor* lookup_assigned(uint16_t assigned) {{
    size_t low = 0;
    size_t high = btsig_codec_count;
    while (low < high) {{
        const size_t middle = low + (high - low) / 2;
        if (codecs[middle].uuid < assigned) {{
            low = middle + 1;
        }} else {{
            high = middle;
        }}
    }}
    if (low == btsig_codec_count || codecs[low].uuid != assigned) {{
        return NULL;
    }}
    return codecs[low].descriptor;
}}

btsig_error btsig_characteristic_descriptor_for_uuid(const btsig_uuid* uuid,
                                                     const btsig_characteristic_descriptor** descriptor) {{
    uint16_t assigned = 0;
    const btsig_characteristic_descriptor* found = NULL;
    if (uuid == NULL || descriptor == NULL) {{
        if (descriptor != NULL) {{
            *descriptor = NULL;
        }}
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }}
    *descriptor = NULL;
    if (!uuid_assigned16(uuid, &assigned)) {{
        return btsig_error_from_status(BTSIG_UNKNOWN_UUID);
    }}
    found = lookup_assigned(assigned);
    if (found == NULL) {{
        return btsig_error_from_status(BTSIG_UNKNOWN_UUID);
    }}
    *descriptor = found;
    return btsig_error_from_status(BTSIG_OK);
}}
"""


def _cmake(items: tuple[_Characteristic, ...]) -> str:
    names = "\n".join(f"        {item.name}" for item in _sorted_items(items))
    return (
        'target_sources(btsig PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src/characteristic_dispatch.c")\n'
        'target_include_directories(btsig PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")\n'
        "if(NOT ZEPHYR_BASE)\n"
        "    foreach(btsig_dispatch_name IN ITEMS\n"
        f"{names}\n"
        "    )\n"
        '        string(TOUPPER "${btsig_dispatch_name}" btsig_dispatch_upper)\n'
        '        set(btsig_dispatch_toggle "CONFIG_BTSIG_CHAR_${btsig_dispatch_upper}")\n'
        "        if(${${btsig_dispatch_toggle}})\n"
        "            target_compile_definitions(btsig PRIVATE ${btsig_dispatch_toggle}=1)\n"
        "        endif()\n"
        "    endforeach()\n"
        "endif()\n"
    )


def dispatch_files(items: tuple[_Characteristic, ...], command: str) -> dict[str, str]:
    """Return generated UUID-dispatch paths mapped to file text.

    Args:
        items: Generated characteristic layouts. Rows are sorted by assigned UUID.
        command: Generator command recorded in the generated banner.

    Returns:
        Output path relative to the repository root mapped to source text.
    """
    relative_root = "btsig/generated/characteristic_dispatch"
    return {
        f"{relative_root}/include/btsig/characteristic_dispatch/characteristic_dispatch.h": _header(command),
        f"{relative_root}/src/characteristic_dispatch.c": _source(items, command),
        f"{relative_root}/CMakeLists.txt": _cmake(items),
    }
