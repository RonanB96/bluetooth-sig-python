"""System contract for the checked-in IR JSON schema."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir import encode_json_schema

ROOT = Path(__file__).resolve().parents[4]


def test_frozen_json_schema_matches_bytes() -> None:
    assert encode_json_schema() == (ROOT / "tools/gss_ir/v1.schema.json").read_bytes()
