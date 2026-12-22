"""Prohibited and reserved text outside the declared range.

Those sentences are ``BTSIG_OUT_OF_RANGE`` at decode. They are not sentinels
and they are not IR fields.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .result import Unsupported

_RULE = "prohibited"
_KNOWN = (
    re.compile(r"All other values are prohibited\.?", re.IGNORECASE),
    re.compile(r"All other values are reserved for future use\.?", re.IGNORECASE),
    re.compile(r"All other values:\s*Reserved for Future Use\.?", re.IGNORECASE),
    re.compile(
        r"(?:0x[0-9A-Fa-f]+|\d+)\s*[\u2013\u2014-]\s*(?:0x[0-9A-Fa-f]+|\d+)\s*:\s*Reserved for Future Use\.?",
        re.IGNORECASE,
    ),
    re.compile(
        r"All not already defined Hamming code values within 0x00 and 0xFF are reserved for future use\.?",
        re.IGNORECASE,
    ),
)
# The field is the reserved slot, or the byte is reserved for the OEM. Neither sentence is a hole
# in some other field's declared range. RFU send-side zeroing stays under KC-002.
_BENIGN = (
    re.compile(r"(?:^|\.\s+|\n)Reserved for Future Use(?:\s*\(RFU\))?\.?", re.IGNORECASE | re.MULTILINE),
    re.compile(r"This byte is reserved for OEM use\.", re.IGNORECASE),
    re.compile(r"Reserved bits shall be set to zero\.?", re.IGNORECASE),
    re.compile(
        r"Reserved for Future Use(?:\s*\(RFU\))? bits(?: in the .+?)? shall be set to 0\.?",
        re.IGNORECASE,
    ),
)
_MENTION = re.compile(r"\b(?:prohibited|reserved)\b", re.IGNORECASE)


@dataclass(frozen=True, kw_only=True)
class OutsideRange:
    """A recognised prohibition that adds no IR member."""

    detail: str


def parse_prohibited(description: str) -> OutsideRange | Unsupported | None:
    """Recognise prohibited and reserved sentences.

    Args:
        description: Raw field description.

    Returns:
        ``None`` when the description does not mention prohibited or reserved
        values, and when every mention names the field or byte itself as reserved.
        An acknowledgement when every mention is the outside-range sentence.
        A hole or an unrecognised mention is unsupported.
    """
    if _MENTION.search(description) is None:
        return None
    remaining = description
    matched = False
    for pattern in _KNOWN:
        if pattern.search(remaining):
            matched = True
            remaining = pattern.sub("", remaining)
    for pattern in _BENIGN:
        remaining = pattern.sub("", remaining)
    if _MENTION.search(remaining) is None:
        if matched:
            return OutsideRange(detail="outside the declared range")
        return None
    return Unsupported(rule=_RULE, detail="prohibited or reserved text is not outside the declared range")
