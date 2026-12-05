"""System test for the absence of handwritten GSS overrides."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.sources.overrides import (
    gss_characteristic_ids,
    handwritten_gss_overlaps,
    handwritten_override_ids,
    warn_handwritten_gss_overlaps,
)

ROOT = Path(__file__).resolve().parents[4]


def test_no_handwritten_overrides_remain() -> None:
    override_ids = handwritten_override_ids(ROOT / "btsig/override")
    overlaps = handwritten_gss_overlaps(override_ids, gss_characteristic_ids(ROOT / "bluetooth_sig/gss"))

    assert override_ids == ()
    assert overlaps == ()
    assert warn_handwritten_gss_overlaps(ROOT) == ()
