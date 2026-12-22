"""Decide the generated encode signatures from schema sentinels."""

from __future__ import annotations

from tools.gss_ir.v1 import SentinelMeaning

from .model import _Characteristic, _Member


def schema_has_sentinels(item: _Characteristic) -> bool:
    """Return whether any field declares a sentinel."""
    return any(member.sentinels for member in item.members)


def sentinel_encode_needs_value(item: _Characteristic) -> bool:
    """Return whether sentinel encode still needs the typed value.

    A bit slice is written with its parent word. Every other field must declare
    each schema sentinel meaning, or encode of that meaning still reads the value.
    """
    meanings = _schema_meanings(item)
    if not meanings:
        return False
    return any(_field_needs_value(member, meanings) for member in item.members)


def _schema_meanings(item: _Characteristic) -> frozenset[SentinelMeaning]:
    return frozenset(sentinel.meaning for member in item.members for sentinel in member.sentinels)


def _field_needs_value(member: _Member, meanings: frozenset[SentinelMeaning]) -> bool:
    if member.bit_width:
        return False
    declared = {sentinel.meaning for sentinel in member.sentinels}
    return not meanings <= declared
