"""Unit tests for optional-field presence parsing."""

from __future__ import annotations

import pytest

from tools.gss_ir.normalise.presence import parse_presence
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.v1 import Presence


@pytest.mark.parametrize(
    ("condition", "expected"),
    [
        ("Present if bit 3 of Flags field is set to 1", Presence(bit=3, when_set=True)),
        ("Present if bit 0 of the Flags field is set to 0", Presence(bit=0, when_set=False)),
        ("Abstract description.\nPresent if bit 2 of Flags field is set to 1", Presence(bit=2, when_set=True)),
    ],
)
def test_recognised_condition_gates_the_field(condition: str, expected: Presence) -> None:
    assert parse_presence(condition, "flags") == expected


@pytest.mark.parametrize(
    "condition",
    [
        "Present if bits 3 and 4 of Flags field are set to 1",
        "Present if value of Selector field is 4",
        "Present if bit 1 of Other field is set to 1",
        "Present if bit 1 of Flags field is set to 1 and bit 2 of Flags field is set to 1",
        "Always present unless bit 1 of Flags field is set to 1. Present if bit 1 of Flags field is set to 0",
    ],
)
def test_other_present_if_forms_are_rejected(condition: str) -> None:
    result = parse_presence(condition, "flags")

    assert isinstance(result, Unsupported)
    assert result.rule == "presence"
