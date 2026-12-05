"""Optional fields gated by one bit of the leading flags field."""

from __future__ import annotations

import re

from tools.gss_ir.v1 import Presence

from .field_name import parse_field_name
from .result import Unsupported

_RULE = "presence"
_MENTION = re.compile(r"present\s+if", re.IGNORECASE)
_CONDITION = re.compile(
    r"^\s*Present if bit (?P<bit>\d+) of (?:the )?(?P<flags>.+?) field is set to (?P<value>[01])\.?\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_OPTIONAL_SIZE = re.compile(r"0 or (?P<width>\d+)\Z")


def parse_presence(description: str, leader_name: str) -> Presence | Unsupported | None:
    """Read the one presence form the schema uses.

    Args:
        description: Raw field description.
        leader_name: Normalised name of the first field of the characteristic.

    Returns:
        The presence rule, ``None`` when the description states none, or an unsupported
        result for any other "Present if" wording.
    """
    if _MENTION.search(description) is None:
        return None
    matches = list(_CONDITION.finditer(description))
    if len(matches) != 1 or len(_MENTION.findall(description)) != 1:
        return Unsupported(rule=_RULE, detail="presence condition is not one bit of the leading flags field")
    match = matches[0]
    flags = parse_field_name(match["flags"])
    if isinstance(flags, Unsupported) or flags != leader_name:
        return Unsupported(rule=_RULE, detail=f"presence is gated on '{match['flags']}', not the leading field")
    return Presence(bit=int(match["bit"]), when_set=match["value"] == "1")


def optional_size(size: str) -> str | None:
    """Return the width of a ``0 or N`` size as a plain size, or ``None`` for any other size.

    Args:
        size: Raw ``size`` string.

    Returns:
        The width text, or ``None``.
    """
    match = _OPTIONAL_SIZE.fullmatch(size)
    return None if match is None else match["width"]
