"""Emit generated service UUID rows, membership tables, and the membership helper."""

from __future__ import annotations

import shutil
from pathlib import Path

from tools.gss_ir.service_membership import ServiceMembership, ServiceMembershipTables, normalise_service_membership
from tools.gss_ir.sources import GssSourceError

from .formatting import format_c_sources
from .model import EmitError
from .text import _banner


def _service_uuid_rows(tables: ServiceMembershipTables) -> str:
    entries = "\n".join(f"    0x{row.uuid:04X}, /* {row.name} {row.identifier} */" for row in tables.services)
    return f"static const uint16_t service_uuids[] = {{\n{entries}\n}};"


def _uuid_memberships(tables: ServiceMembershipTables) -> tuple[ServiceMembership, ...]:
    return tuple(membership for membership in tables.memberships if membership.service_uuid is not None)


def _identifier_lists(tables: ServiceMembershipTables) -> str:
    lines: list[str] = []
    for membership in tables.memberships:
        lines.append(f"/* {membership.service_identifier} */")
        lines.extend(f"/* {row.identifier} */" for row in membership.characteristics)
    return "\n".join(lines)


def _membership_characteristic_tables(tables: ServiceMembershipTables) -> str:
    blocks: list[str] = []
    for membership in _uuid_memberships(tables):
        assert membership.service_uuid is not None
        entries = "\n".join(f"    0x{row.uuid:04X}, /* {row.identifier} */" for row in membership.characteristics)
        symbol = f"permitted_{membership.service_uuid:04x}"
        blocks.append(f"static const uint16_t {symbol}[] = {{\n{entries}\n}};")
    return "\n\n".join(blocks)


def _membership_rows(tables: ServiceMembershipTables) -> str:
    entries = "\n".join(
        (
            f"    {{0x{membership.service_uuid:04X}, permitted_{membership.service_uuid:04x}, "
            f"sizeof(permitted_{membership.service_uuid:04x}) / sizeof(permitted_{membership.service_uuid:04x}[0])}},"
            f" /* {membership.service_identifier} */"
        )
        for membership in _uuid_memberships(tables)
    )
    return f"static const btsig_service_membership membership_rows[] = {{\n{entries}\n}};"


def _header(command: str) -> str:
    return f"""{_banner(command)}#ifndef BTSIG_SERVICE_MEMBERSHIP_H
#define BTSIG_SERVICE_MEMBERSHIP_H

#include "btsig/types/status.h"
#include "btsig/types/uuid.h"

#ifdef __cplusplus
extern "C" {{
#endif

/**
 * Accept a characteristic UUID on a service UUID when the generated membership
 * table permits that pair. A 128-bit UUID that is not a SIG-base alias is not a
 * SIG service or characteristic.
 */
btsig_error btsig_service_permits_characteristic(const btsig_uuid* service_uuid,
                                                 const btsig_uuid* characteristic_uuid);

#ifdef __cplusplus
}}
#endif

#endif // BTSIG_SERVICE_MEMBERSHIP_H
"""


def _source(tables: ServiceMembershipTables, command: str) -> str:
    return f"""{_banner(command)}#include "btsig/service_membership/service_membership.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct btsig_service_membership {{
    uint16_t service_uuid;
    const uint16_t* characteristics;
    size_t characteristic_count;
}} btsig_service_membership;

{_service_uuid_rows(tables)}

{_identifier_lists(tables)}

{_membership_characteristic_tables(tables)}

{_membership_rows(tables)}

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

static bool assigned_service_uuid(uint16_t service_uuid) {{
    size_t low = 0;
    size_t high = sizeof(service_uuids) / sizeof(service_uuids[0]);
    while (low < high) {{
        const size_t middle = low + (high - low) / 2;
        if (service_uuids[middle] < service_uuid) {{
            low = middle + 1;
        }} else {{
            high = middle;
        }}
    }}
    return low < (sizeof(service_uuids) / sizeof(service_uuids[0])) && service_uuids[low] == service_uuid;
}}

static const btsig_service_membership* membership_for_service(uint16_t service_uuid) {{
    size_t low = 0;
    size_t high = sizeof(membership_rows) / sizeof(membership_rows[0]);
    while (low < high) {{
        const size_t middle = low + (high - low) / 2;
        if (membership_rows[middle].service_uuid < service_uuid) {{
            low = middle + 1;
        }} else {{
            high = middle;
        }}
    }}
    if (low == (sizeof(membership_rows) / sizeof(membership_rows[0])) ||
        membership_rows[low].service_uuid != service_uuid) {{
        return NULL;
    }}
    return &membership_rows[low];
}}

static bool membership_permits(const btsig_service_membership* membership, uint16_t characteristic_uuid) {{
    size_t low = 0;
    size_t high = membership->characteristic_count;
    while (low < high) {{
        const size_t middle = low + (high - low) / 2;
        if (membership->characteristics[middle] < characteristic_uuid) {{
            low = middle + 1;
        }} else {{
            high = middle;
        }}
    }}
    return low < membership->characteristic_count && membership->characteristics[low] == characteristic_uuid;
}}

btsig_error btsig_service_permits_characteristic(const btsig_uuid* service_uuid,
                                                 const btsig_uuid* characteristic_uuid) {{
    uint16_t service = 0;
    uint16_t characteristic = 0;
    const btsig_service_membership* membership = NULL;
    if (service_uuid == NULL || characteristic_uuid == NULL) {{
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }}
    if (!uuid_as_uuid16(service_uuid, &service) || !uuid_as_uuid16(characteristic_uuid, &characteristic)) {{
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }}
    if (!assigned_service_uuid(service)) {{
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }}
    membership = membership_for_service(service);
    if (membership == NULL || !membership_permits(membership, characteristic)) {{
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }}
    return btsig_error_from_status(BTSIG_OK);
}}
"""


def emit_service_membership(*, root: Path, output_root: Path, command: str) -> dict[str, bytes]:
    """Emit generated service membership headers, source, and build integration.

    Args:
        root: Repository root used to read Assigned Numbers and the Battery table.
        output_root: Directory that receives ``btsig/generated/service_membership``.
        command: Generator command recorded in the generated banner.

    Returns:
        Output path relative to ``output_root`` mapped to written bytes.

    Raises:
        EmitError: If a source table cannot be normalised or formatting fails.
    """
    try:
        tables = normalise_service_membership(root)
    except (GssSourceError, OSError) as error:
        detail = error.detail if isinstance(error, GssSourceError) else str(error)
        raise EmitError(f"Service membership: {detail}") from error
    relative_root = Path("btsig/generated/service_membership")
    generated = output_root / relative_root
    if generated.is_dir():
        shutil.rmtree(generated)
    files = {
        relative_root / "include/btsig/service_membership/service_membership.h": _header(command),
        relative_root / "src/service_membership.c": _source(tables, command),
        relative_root / "CMakeLists.txt": (
            'target_sources(btsig PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src/service_membership.c")\n'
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
