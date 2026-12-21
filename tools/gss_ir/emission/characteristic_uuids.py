"""Emit the generated characteristic UUID registry."""

from __future__ import annotations

from .kconfig import _kconfig_symbol
from .model import _Characteristic
from .text import _banner, _guard


def _sorted_characteristics(items: tuple[_Characteristic, ...]) -> tuple[_Characteristic, ...]:
    rows = []
    for item in items:
        if item.uuid is None:
            raise ValueError(f"{item.identifier} has no assigned UUID")
        rows.append(item)
    return tuple(sorted(rows, key=lambda item: item.uuid or 0))


def _header(command: str) -> str:
    guard = _guard("characteristic_uuids", "H")
    return f"""{_banner(command)}#ifndef {guard}
#define {guard}

#include "btsig/schema/descriptor.h"
#include "btsig/types/status.h"
#include "btsig/types/uuid.h"

#ifdef __cplusplus
extern "C" {{
#endif

/**
 * Look up the generated characteristic descriptor for an assigned UUID.
 *
 * A 16-bit UUID, a 32-bit alias that fits in 16 bits, and the SIG-base 128-bit
 * form of that alias select the codec. Any other UUID returns
 * @ref BTSIG_UNKNOWN_UUID. A disabled Kconfig characteristic is absent from
 * the registry.
 */
btsig_error btsig_characteristic_descriptor_by_uuid(
    const btsig_uuid* uuid, const btsig_characteristic_descriptor** descriptor);

#ifdef __cplusplus
}}
#endif

#endif // {guard}
"""


def _source(items: tuple[_Characteristic, ...], command: str) -> str:
    rows = _sorted_characteristics(items)
    lines = [
        _banner(command).rstrip("\n"),
        "",
        '#include "btsig/characteristic_uuids/characteristic_uuids.h"',
        "",
        "#include <stdbool.h>",
        "#include <stddef.h>",
        "#include <stdint.h>",
        "",
        "#ifdef BTSIG_HOST_AUTOCONF",
        '#include "autoconf.h"',
        "#endif",
        "",
    ]
    for item in rows:
        lines.append(f"#if !defined(BTSIG_HOST_AUTOCONF) || defined(CONFIG_{_kconfig_symbol(item.name)})")
        lines.append(f'#include "btsig/{item.name}.h"')
        lines.append("#endif")
    lines.extend(
        [
            "",
            "typedef struct characteristic_uuid_row {",
            "    uint16_t uuid;",
            "    const btsig_characteristic_descriptor* (*descriptor)(void);",
            "} characteristic_uuid_row;",
            "",
            "static const characteristic_uuid_row characteristic_uuid_rows[] = {",
        ]
    )
    for item in rows:
        lines.append(f"#if !defined(BTSIG_HOST_AUTOCONF) || defined(CONFIG_{_kconfig_symbol(item.name)})")
        lines.append(f"    /* {item.identifier} */")
        lines.append(f"    {{0x{item.uuid:04X}, btsig_characteristic_descriptor_{item.name}}},")
        lines.append("#endif")
    lines.extend(
        [
            "    {0, NULL},",
            "};",
            "",
            "static bool uuid_as_uuid16(const btsig_uuid* uuid, uint16_t* value) {",
            "    if (uuid->kind == BTSIG_UUID_KIND_16) {",
            "        *value = uuid->as.u16;",
            "        return true;",
            "    }",
            "    if (uuid->kind == BTSIG_UUID_KIND_32 && uuid->as.u32 <= UINT16_MAX) {",
            "        *value = (uint16_t)uuid->as.u32;",
            "        return true;",
            "    }",
            "    if (uuid->kind == BTSIG_UUID_KIND_128 && btsig_uuid128_on_base(uuid->as.u128)) {",
            "        *value = btsig_uuid16_read(uuid->as.u128 + BTSIG_BASE_UUID_16_OFFSET);",
            "        return true;",
            "    }",
            "    return false;",
            "}",
            "",
            "btsig_error btsig_characteristic_descriptor_by_uuid(",
            "    const btsig_uuid* uuid, const btsig_characteristic_descriptor** descriptor) {",
            "    uint16_t value = 0;",
            "    size_t low = 0;",
            "    size_t high = (sizeof(characteristic_uuid_rows) / sizeof(characteristic_uuid_rows[0])) - 1U;",
            "    if (uuid == NULL || descriptor == NULL) {",
            "        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);",
            "    }",
            "    if (!uuid_as_uuid16(uuid, &value)) {",
            "        return btsig_error_from_status(BTSIG_UNKNOWN_UUID);",
            "    }",
            "    while (low < high) {",
            "        const size_t middle = low + (high - low) / 2;",
            "        if (characteristic_uuid_rows[middle].uuid < value) {",
            "            low = middle + 1;",
            "        } else {",
            "            high = middle;",
            "        }",
            "    }",
            "    if (low == ((sizeof(characteristic_uuid_rows) / sizeof(characteristic_uuid_rows[0])) - 1U) ||",
            "        characteristic_uuid_rows[low].uuid != value) {",
            "        return btsig_error_from_status(BTSIG_UNKNOWN_UUID);",
            "    }",
            "    *descriptor = characteristic_uuid_rows[low].descriptor();",
            "    return btsig_error_from_status(BTSIG_OK);",
            "}",
            "",
        ]
    )
    return "\n".join(lines)


def _cmake() -> str:
    return (
        'target_sources(btsig PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src/characteristic_uuids.c")\n'
        'target_include_directories(btsig PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")\n'
        "if(NOT ZEPHYR_BASE)\n"
        "    target_compile_definitions(btsig PRIVATE BTSIG_HOST_AUTOCONF=1)\n"
        '    target_include_directories(btsig PRIVATE "${CMAKE_BINARY_DIR}/btsig")\n'
        "endif()\n"
    )


def emit_characteristic_uuids(
    items: tuple[_Characteristic, ...],
    *,
    command: str,
) -> dict[str, str]:
    """Return generated UUID-registry paths mapped to file text.

    Args:
        items: Emitted characteristic layouts.
        command: Generator command recorded in the generated banner.

    Returns:
        Paths relative to the repository root.
    """
    root = "btsig/generated/characteristic_uuids"
    return {
        f"{root}/include/btsig/characteristic_uuids/characteristic_uuids.h": _header(command),
        f"{root}/src/characteristic_uuids.c": _source(items, command),
        f"{root}/CMakeLists.txt": _cmake(),
    }
