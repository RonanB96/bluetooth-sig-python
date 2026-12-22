"""Characteristic and enumeration naming for C output."""

from __future__ import annotations

from tools.gss_ir.enum_types import PUBLIC_C_TYPE_NAMES, EnumerationTypeError, assign_enumeration_names
from tools.gss_ir.v1 import IrDocument

from .model import EmitError


def _short_name(identifier: str) -> str:
    # A dotted SIG group such as ``gap.`` joins with ``_``, as enumeration type names already do.
    name = (
        identifier.removeprefix("org.bluetooth.characteristic.")
        .removeprefix("org.bluetooth.ad_type.")
        .removeprefix("org.bluetooth.service_data.")
        .removeprefix("org.bluetooth.descriptor.")
        .removeprefix("gatt.")
        .replace("-", "_")
        .replace(".", "_")
    )
    # Internal C symbols use this name unprefixed, so it cannot start with a digit.
    if name[:1].isdigit():
        return f"n{name}"
    return name


def _pascal(name: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in name.split("_") if part)


def _snake_pascal(name: str) -> str:
    characters: list[str] = []
    for index, character in enumerate(name):
        if character.isupper() and index:
            characters.append("_")
        characters.append(character.lower())
    return "".join(characters)


def _enum_type(field_name: str, class_name: str) -> str:
    # The characteristic class already uses this PascalCase name.
    type_name = _pascal(field_name)
    if type_name == class_name:
        return f"{type_name}Value"
    return type_name


def _enum_names(documents: tuple[IrDocument, ...]) -> tuple[dict[tuple[str, str], str], frozenset[str]]:
    """Return each field's C enumeration name and the names reused by fields.

    Args:
        documents: IR documents being emitted together.

    Returns:
        Field map ``(identifier, field name)`` to C name, and the names defined once
        in ``enumerations.h``.

    Raises:
        EmitError: If two different tables resolve to one C name.
    """
    grouped: dict[tuple[str, tuple[tuple[str, int], ...]], list[tuple[str, str, str]]] = {}
    for document in documents:
        short = _short_name(document.identifier)
        for field in document.fields:
            if field.value_set is None:
                continue
            key = (field.value_set.value, tuple((item.name, item.value) for item in field.enumerators))
            candidate = f"btsig_{_snake_pascal(_enum_type(field.name, _pascal(short)))}"
            grouped.setdefault(key, []).append((document.identifier, field.name, candidate))
    reserved = set(PUBLIC_C_TYPE_NAMES)
    reserved.update(f"btsig_{_short_name(document.identifier)}" for document in documents)
    try:
        ordered = tuple((key, tuple(uses)) for key, uses in sorted(grouped.items(), key=lambda item: item[0]))
        names = assign_enumeration_names(ordered, reserved)
    except EnumerationTypeError as error:
        raise EmitError(error.detail) from error
    counts: dict[str, int] = {}
    for name in names.values():
        counts[name] = counts.get(name, 0) + 1
    shared = frozenset(name for name, count in counts.items() if count > 1)
    return names, shared
