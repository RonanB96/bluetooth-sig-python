"""Unit tests for the advertising-data assigned-number reader."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources.ad_types import read_ad_types
from tools.gss_ir.sources.errors import GssSourceError

_REPOSITORY = Path(__file__).resolve().parents[5]
_ASSIGNED = _REPOSITORY / "bluetooth_sig/assigned_numbers/core/ad_types.yaml"


def test_ad_type_reader_returns_the_assigned_name_and_reference() -> None:
    assigned = read_ad_types(_ASSIGNED)
    flags = assigned[0x01][0]
    shared = [item.name for item in assigned[0x10]]

    assert flags.name == "Flags"
    assert flags.reference == "Core Specification Supplement, Part A, Section 1.3"
    assert flags.value == 0x01
    assert shared == ["Device ID", "Security Manager TK Value"]
    assert all(0 <= value <= 0xFF for value in assigned)


def test_ad_type_reader_rejects_a_repeated_value(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "ad_types.yaml",
        """
ad_types:
  - value: 0x7E
    name: Sample Signal
    reference: Abstract
  - value: 126
    name: Sample Signal
    reference: Abstract again
""",
    )

    with pytest.raises(GssSourceError, match="repeats AD type 0x7E 'Sample Signal'"):
        read_ad_types(path)


def test_ad_type_reader_rejects_a_missing_name(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "ad_types.yaml",
        """
ad_types:
  - value: 0x7E
    reference: Abstract
""",
    )

    with pytest.raises(GssSourceError, match="has no name"):
        read_ad_types(path)


def test_ad_type_reader_rejects_a_value_outside_one_octet(unit_files: FakeFileTree) -> None:
    path = unit_files.write(
        "ad_types.yaml",
        """
ad_types:
  - value: 0x100
    name: Sample Signal
    reference: Abstract
""",
    )

    with pytest.raises(GssSourceError, match="outside the 8-bit range"):
        read_ad_types(path)
