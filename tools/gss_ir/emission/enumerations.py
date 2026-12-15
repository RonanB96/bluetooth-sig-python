"""Render C enumeration declarations and shared enumeration files."""

from __future__ import annotations

from tools.gss_ir.v1 import Enumerator, ValueSet

from .model import _Characteristic, _Member
from .text import _banner

_UNSIGNED_INT_BITS = 32


def _enumerator_expr(member: _Member, enumerator: Enumerator) -> str:
    if member.value_set is ValueSet.FLAGS:
        bit = enumerator.value.bit_length() - 1
        # `1U << 32` is undefined when unsigned int is 32 bits.
        if bit >= _UNSIGNED_INT_BITS:
            return f"1ULL << {bit}"
        return f"1U << {bit}"
    if enumerator.value >= 2**31:
        return f"{enumerator.value}U"
    return str(enumerator.value)


def _c_constant(member: _Member, enumerator: Enumerator) -> str:
    name = f"{member.c_enum_type.upper()}_{enumerator.name.upper()}"
    if member.c_enum_is_typedef:
        return f"static const {member.c_enum_type} {name} = {_enumerator_expr(member, enumerator)};"
    return f"    {name} = {_enumerator_expr(member, enumerator)},"


def _c_enumerations(members: tuple[_Member, ...], *, include_shared: bool) -> str:
    blocks: list[str] = []
    for member in members:
        if member.array:
            continue
        if not member.c_enum_type:
            continue
        if member.enum_shared != include_shared:
            continue
        if member.c_enum_is_typedef:
            width = "uint64_t" if member.value_kind == "BTSIG_VALUE_UINT64" else "uint32_t"
            constants = "\n".join(_c_constant(member, enumerator) for enumerator in member.enumerators)
            blocks.append(f"typedef {width} {member.c_enum_type};\n{constants}\n")
            continue
        constants = "\n".join(_c_constant(member, enumerator) for enumerator in member.enumerators)
        blocks.append(f"enum {member.c_enum_type} {{\n{constants}\n}};\n")
    if not blocks:
        return ""
    return "\n".join(blocks) + "\n"


def _shared_enum_header(members: tuple[_Member, ...], command: str) -> str:
    body = _c_enumerations(members, include_shared=True)
    return (
        f"{_banner(command)}"
        "#ifndef BTSIG_ENUMERATIONS_H\n"
        "#define BTSIG_ENUMERATIONS_H\n\n"
        "#include <stdint.h>\n\n"
        f"{body}"
        "#endif // BTSIG_ENUMERATIONS_H\n"
    )


def _shared_enum_source(members: tuple[_Member, ...], command: str) -> str:
    lines = [_banner(command).rstrip("\n"), "", '#include "btsig/enumerations.h"', ""]
    for member in members:
        if member.array:
            continue
        stored = member.c_enum_type if member.c_enum_is_typedef else f"enum {member.c_enum_type}"
        lines.append(f'_Static_assert(sizeof({stored}) == {member.size}, "enumeration width");')
    lines.append("")
    return "\n".join(lines)


def _shared_enum_members(layouts: tuple[_Characteristic, ...]) -> tuple[_Member, ...]:
    seen: set[str] = set()
    members: list[_Member] = []
    for item in layouts:
        for member in item.members:
            if member.array:
                continue
            if not member.enum_shared or member.c_enum_type in seen:
                continue
            seen.add(member.c_enum_type)
            members.append(member)
    return tuple(sorted(members, key=lambda member: member.c_enum_type))
