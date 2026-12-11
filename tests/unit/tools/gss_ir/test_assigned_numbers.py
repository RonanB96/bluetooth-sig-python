"""Tests for Assigned Numbers normalisation and emission."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.assigned_numbers import normalise_assigned_numbers
from tools.gss_ir.emission.assigned_numbers import emit_assigned_numbers

ROOT = Path(__file__).resolve().parents[4]


def test_real_assigned_numbers_are_sorted_and_exact() -> None:
    tables = normalise_assigned_numbers(ROOT)

    assert all(left.value < right.value for left, right in zip(tables.companies, tables.companies[1:], strict=False))
    assert all(left.value < right.value for left, right in zip(tables.services, tables.services[1:], strict=False))
    assert all(
        left.value < right.value for left, right in zip(tables.appearances, tables.appearances[1:], strict=False)
    )
    assert tables.services[0].value >= 0
    assert any(row.value == 0x180D and row.name == "Heart Rate" for row in tables.services)
    assert any(row.value == 0x0083 and row.name == "Laptop" for row in tables.appearances)


def test_assigned_numbers_emission_uses_public_common_lookup_api(tmp_path: Path) -> None:
    emitted = emit_assigned_numbers(root=ROOT, output_root=tmp_path, command="python -m tools.gss_ir.emit_cpp")
    header = emitted["btsig/generated/assigned_numbers/include/btsig/assigned_numbers/assigned_numbers.h"].decode()
    source = emitted["btsig/generated/assigned_numbers/src/assigned_numbers.c"].decode()

    assert "btsig_company_name" in header
    assert "btsig_service_uuid_name" in header
    assert "btsig_appearance_name" in header
    assert "btsig_uuid128_on_base" in source
    assert "lookup_name(" in source
    assert "BTSIG_WIRE_" not in source
