"""Optional fields gated by one bit of the leading flags field."""

from __future__ import annotations

import re

from tools.gss_ir.v1 import PRESENCE_CODE_MAX, Presence

from .field_name import parse_field_name
from .result import Unsupported

_RULE = "presence"
_MENTION = re.compile(r"present\s+if", re.IGNORECASE)
_CONDITION = re.compile(
    r"^\s*Present if bit (?P<bit>\d+) of (?:the )?(?P<flags>.+?) field is set to (?P<value>[01])\.?\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_CODE_CONDITION = re.compile(
    r"^\s*Present if the (?P<field>.+?) field is (?P<codes>0x[0-9A-Fa-f]+(?:\s*,\s*0x[0-9A-Fa-f]+)*"
    r"(?:\s+or\s+0x[0-9A-Fa-f]+)?)\.?\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_CODE = re.compile(r"0x[0-9A-Fa-f]+")
_OPTIONAL_SIZE = re.compile(r"0 or (?P<width>\d+)\Z")
_OPTIONAL_ATTACHED_SIZE = re.compile(r"0 to n\Z", re.IGNORECASE)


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
    bit_matches = list(_CONDITION.finditer(description))
    code_matches = list(_CODE_CONDITION.finditer(description))
    if len(_MENTION.findall(description)) != 1 or len(bit_matches) + len(code_matches) != 1:
        return Unsupported(rule=_RULE, detail="presence condition is not one bit of the leading flags field")
    if code_matches:
        match = code_matches[0]
        leader = parse_field_name(match["field"])
        if isinstance(leader, Unsupported) or leader != leader_name:
            return Unsupported(rule=_RULE, detail=f"presence is gated on '{match['field']}', not the leading field")
        codes = tuple(int(token, 16) for token in _CODE.findall(match["codes"]))
        if not codes or any(code > PRESENCE_CODE_MAX for code in codes) or len(set(codes)) != len(codes):
            return Unsupported(rule=_RULE, detail="presence codes must be unique 4-bit values")
        return Presence(bit=0, when_set=True, codes=codes)
    match = bit_matches[0]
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
    if match is not None:
        return match["width"]
    if _OPTIONAL_ATTACHED_SIZE.fullmatch(size.strip()) is not None:
        return "n"
    return None
