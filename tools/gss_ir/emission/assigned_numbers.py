"""Emit exact Assigned Numbers display-name tables."""

from __future__ import annotations

import shutil
from pathlib import Path

from tools.gss_ir.assigned_numbers import AssignedNumericName, normalise_assigned_numbers
from tools.gss_ir.sources import GssSourceError

from .formatting import format_c_sources
from .model import EmitError
from .text import _banner


def _string_table(
    rows: tuple[AssignedNumericName, ...],
    offsets: dict[tuple[int, str], int],
    start: int,
) -> tuple[str, int]:
    chunks: list[str] = []
    offset = start
    for row in rows:
        offsets[(row.value, row.name)] = offset
        octets = row.name.encode("utf-8") + b"\0"
        chunks.append("    " + ", ".join(f"0x{byte:02X}" for byte in octets) + ",")
        offset += len(octets)
    return "\n".join(chunks), offset


def _row_table(symbol: str, rows: tuple[AssignedNumericName, ...], offsets: dict[tuple[int, str], int]) -> str:
    entries = "\n".join(f"    {{0x{row.value:04X}, {offsets[(row.value, row.name)]}}}," for row in rows)
    return f"static const btsig_assigned_name {symbol}[] = {{\n{entries}\n}};"


def _source(
    companies: tuple[AssignedNumericName, ...],
    services: tuple[AssignedNumericName, ...],
    appearances: tuple[AssignedNumericName, ...],
    command: str,
) -> str:
    offsets: dict[tuple[int, str], int] = {}
    chunks: list[str] = []
    offset = 0
    for rows in (companies, services, appearances):
        body, offset = _string_table(rows, offsets, offset)
        chunks.append(body)
    strings = "\n".join(chunks).rstrip()
    return f"""{_banner(command)}#include "btsig/assigned_numbers/assigned_numbers.h"

#include <stddef.h>
#include <stdint.h>

typedef struct btsig_assigned_name {{
    uint16_t value;
    uint32_t text_offset;
}} btsig_assigned_name;

static const uint8_t assigned_names[] = {{
{strings}
}};

{_row_table("company_rows", companies, offsets)}

{_row_table("service_rows", services, offsets)}

{_row_table("appearance_rows", appearances, offsets)}

static const char* lookup_name(const btsig_assigned_name* rows, size_t count, uint16_t value) {{
    size_t low = 0;
    size_t high = count;
    while (low < high) {{
        const size_t middle = low + (high - low) / 2;
        if (rows[middle].value < value) {{
            low = middle + 1;
        }} else {{
            high = middle;
        }}
    }}
    if (low == count || rows[low].value != value) {{
        return NULL;
    }}
    return (const char*)(assigned_names + rows[low].text_offset);
}}

const char* btsig_company_name(uint16_t company_identifier) {{
    return lookup_name(company_rows, sizeof(company_rows) / sizeof(company_rows[0]), company_identifier);
}}

const char* btsig_service_uuid_name(const btsig_uuid* uuid) {{
    uint16_t value;
    if (uuid == NULL) {{
        return NULL;
    }}
    if (uuid->kind == BTSIG_UUID_KIND_16) {{
        value = uuid->as.u16;
    }} else if (uuid->kind == BTSIG_UUID_KIND_32 && uuid->as.u32 <= UINT16_MAX) {{
        value = (uint16_t)uuid->as.u32;
    }} else if (uuid->kind == BTSIG_UUID_KIND_128 && btsig_uuid128_on_base(uuid->as.u128)) {{
        value = btsig_uuid16_read(uuid->as.u128 + BTSIG_BASE_UUID_16_OFFSET);
    }} else {{
        return NULL;
    }}
    return lookup_name(service_rows, sizeof(service_rows) / sizeof(service_rows[0]), value);
}}

const char* btsig_appearance_name(uint16_t appearance) {{
    return lookup_name(appearance_rows, sizeof(appearance_rows) / sizeof(appearance_rows[0]), appearance);
}}
"""


def _header(command: str) -> str:
    return f"""{_banner(command)}#ifndef BTSIG_ASSIGNED_NUMBERS_H
#define BTSIG_ASSIGNED_NUMBERS_H

#include "btsig/types/uuid.h"

#include <stdint.h>

#ifdef __cplusplus
extern "C" {{
#endif

/** Return an assigned company name, or NULL for an unknown identifier. */
const char* btsig_company_name(uint16_t company_identifier);

/** Return an assigned service/service-class name for an exact 16/32/128-bit alias, or NULL. */
const char* btsig_service_uuid_name(const btsig_uuid* uuid);

/** Return an assigned Appearance category/subcategory name, or NULL. */
const char* btsig_appearance_name(uint16_t appearance);

#ifdef __cplusplus
}}
#endif

#endif // BTSIG_ASSIGNED_NUMBERS_H
"""


def emit_assigned_numbers(*, root: Path, output_root: Path, command: str) -> dict[str, bytes]:
    """Emit generated Assigned Numbers headers, source, and build integration."""
    try:
        tables = normalise_assigned_numbers(root)
    except (GssSourceError, OSError) as error:
        detail = error.detail if isinstance(error, GssSourceError) else str(error)
        raise EmitError(f"Assigned Numbers: {detail}") from error
    relative_root = Path("btsig/generated/assigned_numbers")
    generated = output_root / relative_root
    if generated.is_dir():
        shutil.rmtree(generated)
    files = {
        relative_root / "include/btsig/assigned_numbers/assigned_numbers.h": _header(command),
        relative_root / "src/assigned_numbers.c": _source(
            tables.companies, tables.services, tables.appearances, command
        ),
        relative_root / "CMakeLists.txt": (
            'target_sources(btsig PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src/assigned_numbers.c")\n'
            'target_include_directories(btsig PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")\n'
        ),
    }
    for relative, text in files.items():
        output = output_root / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    c_sources = [output_root / relative for relative in files if relative.suffix in {".c", ".h"}]
    if c_sources:
        format_c_sources(c_sources, root / "btsig" / ".clang-format")
    return {path.as_posix(): (output_root / path).read_bytes() for path in files}
