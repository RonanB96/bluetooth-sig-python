"""Render the advertising registry and generated output root."""

from __future__ import annotations

from .model import _Characteristic
from .text import _banner, _guard


def _ad_root_cmake(items: tuple[_Characteristic, ...]) -> str:
    lines = ['target_include_directories(btsig PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/include")']
    lines.extend(f"add_subdirectory({item.name})" for item in items)
    lines.append("target_sources(btsig PRIVATE src/ad_types.c)")
    return "\n".join(lines) + "\n"


def _ad_unit_cmake(name: str) -> str:
    return (
        f"target_sources(btsig PRIVATE src/{name}.c)\n"
        'target_include_directories(btsig PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/include")\n'
    )


def _ad_type_constants(items: tuple[_Characteristic, ...]) -> str:
    lines = ["typedef enum btsig_ad_type {"]
    lines.extend(
        f"    BTSIG_AD_TYPE_{item.name.upper()} = 0x{item.ad_type:02X}," for item in items if item.ad_type is not None
    )
    lines.append("} btsig_ad_type;")
    return "\n".join(lines)


def _ad_registry_header(command: str, items: tuple[_Characteristic, ...]) -> str:
    guard = _guard("ad_types", "H")
    return (
        f"{_banner(command)}"
        f"#ifndef {guard}\n"
        f"#define {guard}\n\n"
        '#include "btsig/schema/descriptor.h"\n'
        "#include <stdint.h>\n\n"
        "#ifdef __cplusplus\n"
        'extern "C" {\n'
        "#endif\n\n"
        f"{_ad_type_constants(items)}\n\n"
        "/** Return the descriptor for a supported AD type, or NULL. */\n"
        "const btsig_schema_descriptor* btsig_ad_type_descriptor(uint8_t value);\n\n"
        "#ifdef __cplusplus\n"
        "}\n"
        "#endif\n\n"
        f"#endif // {guard}\n"
    )


def _ad_registry_source(items: tuple[_Characteristic, ...], command: str) -> str:
    lines = [_banner(command).rstrip("\n"), "", '#include "btsig/ad/ad_types.h"', ""]
    for item in items:
        lines.append(f'#include "btsig/ad/{item.name}.h"')
    lines.extend(
        [
            "",
            "#include <stddef.h>",
            "",
            "typedef const btsig_schema_descriptor* (*ad_descriptor_lookup)(void);",
            "",
            "typedef struct ad_descriptor_entry {",
            "    uint8_t type;",
            "    ad_descriptor_lookup descriptor;",
            "} ad_descriptor_entry;",
            "",
            "static const ad_descriptor_entry ad_descriptors[] = {",
        ]
    )
    for item in items:
        assert item.ad_type is not None
        lines.append(f"    {{BTSIG_AD_TYPE_{item.name.upper()}, btsig_ad_descriptor_{item.name}}},")
    lines.extend(
        [
            "};",
            "",
            "const btsig_schema_descriptor* btsig_ad_type_descriptor(uint8_t value) {",
            "    for (size_t index = 0; index < sizeof ad_descriptors / sizeof ad_descriptors[0]; ++index) {",
            "        if (ad_descriptors[index].type == value) {",
            "            return ad_descriptors[index].descriptor();",
            "        }",
            "    }",
            "    return NULL;",
            "}",
            "",
        ]
    )
    return "\n".join(lines)
