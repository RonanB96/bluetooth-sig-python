"""Resolve a field that refers to another characteristic."""

from __future__ import annotations

from tools.gss_ir.v1 import IDENTIFIER_PREFIX

from .autoref import AutorefKind, autoref_targets
from .field_name import parse_field_name
from .result import Unsupported

_RULE = "struct_ref"
UNNAMED_REFERENCE = "struct reference does not name a characteristic"
_SEVERAL_REFERENCES = "struct reference names more than one characteristic"


def parse_struct_reference(description: str) -> str | Unsupported:
    """Read the one characteristic a ``struct`` field cites.

    A characteristic target is an autoref whose section id is a characteristic
    identifier. A field-table link is ignored. Wording around the link is ignored.

    Args:
        description: Raw description of a ``struct`` field.

    Returns:
        The referenced identifier, or an unsupported result when the description
        does not name one characteristic.
    """
    identifiers = list(
        dict.fromkeys(
            target.identifier
            for target in autoref_targets(description)
            if target.kind is AutorefKind.CHARACTERISTIC and target.identifier is not None
        )
    )
    if not identifiers:
        return Unsupported(rule=_RULE, detail=UNNAMED_REFERENCE)
    if len(identifiers) != 1:
        return Unsupported(rule=_RULE, detail=_SEVERAL_REFERENCES)
    return identifiers[0]


def parse_nested_struct_reference(description: str, identifier: str) -> str | None:
    """Return the same-document field-table slug a ``struct`` cites, if any.

    A nested structure is a ``/field/`` link on this characteristic. A link to
    another document, or more than one field table, is not a nested layout.

    Args:
        description: Raw description of a ``struct`` field.
        identifier: Characteristic that owns the field table.

    Returns:
        The field-table slug, or ``None`` when the description does not name one
        same-document field table.
    """
    slugs: list[str] = []
    for target in autoref_targets(description):
        if target.kind is not AutorefKind.FIELD or target.identifier != identifier:
            continue
        _owner, _separator, slug = target.raw.partition("/field/")
        if slug:
            slugs.append(slug)
    unique = list(dict.fromkeys(slugs))
    if len(unique) != 1:
        return None
    return unique[0]


def copied_field_name(field_label: str, referenced_identifier: str) -> str | Unsupported:
    """Name the copied scalar under the referring field.

    A label that ends with the referenced characteristic's short name keeps the
    distinguishing prefix, so ``Minimum Temperature`` copied from Temperature is
    ``minimum``.

    Args:
        field_label: Raw field label on the referring characteristic.
        referenced_identifier: Characteristic whose scalar is copied.

    Returns:
        The IR field name, or the field-name rule's unsupported result.
    """
    parsed = parse_field_name(field_label)
    if isinstance(parsed, Unsupported):
        return parsed
    short = referenced_identifier.removeprefix(IDENTIFIER_PREFIX)
    suffix = f"_{short}"
    if parsed.endswith(suffix) and len(parsed) > len(suffix):
        return parsed[: -len(suffix)]
    return parsed


def copied_member_name(field_label: str, member_name: str) -> str | Unsupported:
    """Prefix a copied member with the referring field name.

    Args:
        field_label: Raw field label on the referring characteristic.
        member_name: Normalised name of one member of the referenced characteristic.

    Returns:
        The IR field name, or the field-name rule's unsupported result.
    """
    parsed = parse_field_name(field_label)
    if isinstance(parsed, Unsupported):
        return parsed
    if member_name == parsed or member_name.startswith(f"{parsed}_"):
        return member_name
    return f"{parsed}_{member_name}"
