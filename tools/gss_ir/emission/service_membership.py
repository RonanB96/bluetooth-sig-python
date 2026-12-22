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

static bool uuid_matches_assigned(const btsig_uuid* uuid, uint16_t assigned) {{
    const btsig_uuid stored = {{.kind = BTSIG_UUID_KIND_16, .as = {{.u16 = assigned}}}};
    return btsig_uuid_equal(uuid, &stored);
}}

static bool assigned_service_uuid(const btsig_uuid* service_uuid) {{
    size_t index = 0;
    const size_t count = sizeof(service_uuids) / sizeof(service_uuids[0]);
    for (index = 0; index < count; index++) {{
        if (uuid_matches_assigned(service_uuid, service_uuids[index])) {{
            return true;
        }}
    }}
    return false;
}}

static const btsig_service_membership* membership_for_service(const btsig_uuid* service_uuid) {{
    size_t index = 0;
    const size_t count = sizeof(membership_rows) / sizeof(membership_rows[0]);
    for (index = 0; index < count; index++) {{
        if (uuid_matches_assigned(service_uuid, membership_rows[index].service_uuid)) {{
            return &membership_rows[index];
        }}
    }}
    return NULL;
}}

static bool membership_permits(const btsig_service_membership* membership, const btsig_uuid* characteristic_uuid) {{
    size_t index = 0;
    for (index = 0; index < membership->characteristic_count; index++) {{
        if (uuid_matches_assigned(characteristic_uuid, membership->characteristics[index])) {{
            return true;
        }}
    }}
    return false;
}}

btsig_error btsig_service_permits_characteristic(const btsig_uuid* service_uuid,
                                                 const btsig_uuid* characteristic_uuid) {{
    const btsig_service_membership* membership = NULL;
    if (service_uuid == NULL || characteristic_uuid == NULL) {{
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }}
    if (!assigned_service_uuid(service_uuid)) {{
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }}
    membership = membership_for_service(service_uuid);
    if (membership == NULL || !membership_permits(membership, characteristic_uuid)) {{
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
