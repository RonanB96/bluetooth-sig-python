"""Unit tests for assigned-number input validation."""

from __future__ import annotations

import pytest

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.assigned_number import parse_assigned_number, read_assigned_entries, read_assigned_uuids
from tools.gss_ir.sources.errors import GssSourceError


@pytest.mark.parametrize(("value", "expected"), [(0, 0), (65535, 0xFFFF), ("0x2A19", 0x2A19), (" 42 ", 42)])
def test_assigned_number_accepts_the_two_documented_forms(value: object, expected: int) -> None:
    assert parse_assigned_number(value, location="fixture") == expected


@pytest.mark.parametrize("value", [True, -1, 65536, "invalid", [], None])
def test_assigned_number_rejects_non_16_bit_values(value: object) -> None:
    with pytest.raises(GssSourceError, match="16-bit"):
        parse_assigned_number(value, location="fixture")


@pytest.mark.parametrize(
    ("document", "detail"),
    [
        ("{}", "has no uuid list"),
        ("uuids:\n  - 1\n", "entry 0 must be a mapping"),
        ("uuids:\n  - uuid: '1'\n", "entry 0 has no id"),
        (
            "uuids:\n  - id: same\n    uuid: '1'\n  - id: same\n    uuid: '2'\n",
            "duplicate test UUID",
        ),
        ("uuids:\n  - id: missing_name\n    uuid: '1'\n", "has no name"),
    ],
)
def test_assigned_entries_report_structural_errors(
    document: str,
    detail: str,
    unit_files: FakeFileTree,
) -> None:
    path = unit_files.write("numbers.yaml", document)

    with pytest.raises(GssSourceError, match=detail):
        read_assigned_entries(path, key_name="test UUID")


def test_uuid_map_does_not_require_display_names(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "numbers.yaml",
        "uuids:\n  - id: org.bluetooth.unit.example\n    uuid: '0x2700'\n",
    )

    assert read_assigned_uuids(path, key_name="unit UUID") == {"org.bluetooth.unit.example": 0x2700}
