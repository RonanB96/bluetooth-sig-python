"""Unit tests for handwritten override discovery."""

from __future__ import annotations

import warnings

from pytest import MonkeyPatch

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir.sources import overrides
from tools.gss_ir.sources.overrides import handwritten_override_ids


def test_handwritten_gss_overlap_warns(monkeypatch: MonkeyPatch, unit_files: FakeFileTree) -> None:
    identifier = "org.bluetooth.characteristic.battery_level"
    monkeypatch.setattr(overrides, "handwritten_override_ids", lambda path: (identifier,))
    monkeypatch.setattr(overrides, "gss_characteristic_ids", lambda path: {identifier})
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        overlaps = overrides.warn_handwritten_gss_overlaps(unit_files.root)

    assert overlaps == ("org.bluetooth.characteristic.battery_level",)
    assert len(caught) == 1
    assert "org.bluetooth.characteristic.battery_level" in str(caught[0].message)
    assert "GSS" in str(caught[0].message)


def test_override_discovery_ignores_non_c_and_deduplicates_ids(unit_files: FakeFileTree) -> None:
    identifier = "org.bluetooth.characteristic.battery_level"
    unit_files.write("btsig/override/battery_level/src/one.c", identifier)
    unit_files.write("btsig/override/battery_level/src/two.c", f"{identifier}\n{identifier}")
    unit_files.write("btsig/override/battery_level/include/header.h", identifier)
    unit_files.write("btsig/override/unknown/src/no_identifier.c", "generated codec")

    assert handwritten_override_ids(unit_files.root / "btsig/override") == (identifier,)
