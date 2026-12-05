"""Read autoref targets from SIG description text.

The target is the text inside an ``autoref`` ``sec`` link. Wording around the
link is not interpreted.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from tools.gss_ir.v1 import IDENTIFIER_PREFIX

_MARKER = r"\autoref{sec:"
_FIELD = "/field/"


class AutorefKind(Enum):
    """What an autoref section id points at."""

    CHARACTERISTIC = "characteristic"
    FIELD = "field"
    OTHER = "other"


@dataclass(frozen=True)
class AutorefTarget:
    """One autoref section target."""

    raw: str
    kind: AutorefKind
    identifier: str | None


def _classify(raw: str) -> AutorefTarget:
    if raw.startswith(IDENTIFIER_PREFIX) and _FIELD in raw:
        identifier, _separator, _rest = raw.partition(_FIELD)
        if identifier.startswith(IDENTIFIER_PREFIX) and "/" not in identifier:
            return AutorefTarget(raw, AutorefKind.FIELD, identifier)
    if raw.startswith(IDENTIFIER_PREFIX) and "/" not in raw:
        return AutorefTarget(raw, AutorefKind.CHARACTERISTIC, raw)
    return AutorefTarget(raw, AutorefKind.OTHER, None)


def autoref_targets(description: str) -> tuple[AutorefTarget, ...]:
    """Return every autoref section target in order.

    Args:
        description: Raw field or characteristic description.

    Returns:
        Targets in the order they appear. An unclosed marker is ignored.
    """
    targets: list[AutorefTarget] = []
    start = 0
    while True:
        index = description.find(_MARKER, start)
        if index < 0:
            break
        value_start = index + len(_MARKER)
        value_end = description.find("}", value_start)
        if value_end < 0:
            break
        targets.append(_classify(description[value_start:value_end].strip()))
        start = value_end + 1
    return tuple(targets)
