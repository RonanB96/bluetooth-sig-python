"""Unit tests for the matching normaliser module."""

from __future__ import annotations

from tools.gss_ir.normalise.autoref import AutorefKind, autoref_targets


def test_autoref_targets_keep_characteristic_and_field_links() -> None:
    description = (
        "Refer to \\autoref{sec:org.bluetooth.characteristic.date_time}.\n"
        "See \\autoref{sec:org.bluetooth.characteristic.csc_measurement/field/wheel_revolution_data}."
    )

    targets = autoref_targets(description)

    assert [target.kind for target in targets] == [AutorefKind.CHARACTERISTIC, AutorefKind.FIELD]
    assert targets[0].identifier == "org.bluetooth.characteristic.date_time"
    assert targets[1].identifier == "org.bluetooth.characteristic.csc_measurement"
    assert targets[1].raw.endswith("/field/wheel_revolution_data")
