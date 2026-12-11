"""Unit tests for assigned-number input validation."""

from __future__ import annotations

import pytest

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.assigned_number import (
    parse_assigned_number,
    read_appearance_values,
    read_assigned_entries,
    read_assigned_uuids,
    read_company_identifiers,
)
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


def test_company_reader_rejects_duplicate_numeric_values(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "companies.yaml",
        "company_identifiers:\n  - value: 1\n    name: First\n  - value: 0x0001\n    name: Second\n",
    )

    with pytest.raises(GssSourceError, match="duplicate value 0x0001"):
        read_company_identifiers(path)


def test_appearance_reader_composes_category_and_subcategory(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "appearance.yaml",
        """
appearance_values:
  - category: 0x002
    name: Computer
    subcategory:
      - value: 0x03
        name: Laptop
""",
    )

    assert [(entry.value, entry.name) for entry in read_appearance_values(path)] == [
        (0x0080, "Computer"),
        (0x0083, "Laptop"),
    ]


@pytest.mark.parametrize("category, subcategory", [(0x400, 1), (1, 0), (1, 0x40)])
def test_appearance_reader_rejects_invalid_components(
    category: int, subcategory: int, unit_files: FakeFileTree
) -> None:
    path = unit_files.write(
        "appearance.yaml",
        f"""
appearance_values:
  - category: {category}
    name: Invalid
    subcategory:
      - value: {subcategory}
        name: Invalid subtype
""",
    )

    with pytest.raises(GssSourceError, match=r"10 bits|6-bit"):
        read_appearance_values(path)
