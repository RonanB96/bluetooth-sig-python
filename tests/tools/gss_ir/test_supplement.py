"""Supplement documents add or replace SIG GSS characteristic documents."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.normalise import normalise_path
from tools.gss_ir.normalise.assemble import iter_characteristic_paths
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.v1 import WireType

ROOT = Path(__file__).resolve().parents[3]
_SIG_NAME = "org.bluetooth.characteristic.battery_level.yaml"


def _write(directory: Path, name: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text("characteristic: {}\n", encoding="utf-8")
    return path


def test_supplement_replaces_a_sig_document_and_adds_a_missing_one(tmp_path: Path) -> None:
    _write(tmp_path / "bluetooth_sig/gss", _SIG_NAME)
    _write(tmp_path / "bluetooth_sig/gss", "org.bluetooth.characteristic.temperature.yaml")
    replacement = _write(tmp_path / "tools/gss_ir/gss_supplement", _SIG_NAME)
    added = _write(tmp_path / "tools/gss_ir/gss_supplement", "org.bluetooth.characteristic.volume_state.yaml")

    paths = iter_characteristic_paths(tmp_path)

    assert replacement in paths
    assert added in paths
    assert tmp_path / "bluetooth_sig/gss" / _SIG_NAME not in paths
    assert len(paths) == 3


def test_checked_in_supplement_characteristics_normalise() -> None:
    supplement = ROOT / "tools/gss_ir/gss_supplement"
    names = sorted(path.stem for path in supplement.glob("org.bluetooth.characteristic.*.yaml"))

    assert names == [
        "org.bluetooth.characteristic.gap.device_name",
        "org.bluetooth.characteristic.gatt.service_changed",
        "org.bluetooth.characteristic.protocol_mode",
        "org.bluetooth.characteristic.volume_state",
    ]
    results = {name: normalise_path(supplement / f"{name}.yaml", root=ROOT) for name in names}
    assert not any(isinstance(result, Unsupported) for result in results.values())
    device_name = results["org.bluetooth.characteristic.gap.device_name"]
    assert not isinstance(device_name, Unsupported)
    assert device_name.uuid == 0x2A00
    assert device_name.fields[0].wire_type is WireType.UTF8
    assert device_name.fields[0].utf8_capacity == 248
