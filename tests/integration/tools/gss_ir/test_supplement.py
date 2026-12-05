"""Supplement documents add or replace SIG GSS characteristic documents."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.normalise import normalise_path
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.v1 import WireType

ROOT = Path(__file__).resolve().parents[4]


def test_checked_in_supplement_characteristics_normalise() -> None:
    supplement = ROOT / "tools/gss_ir/gss_supplement"
    names = [
        "org.bluetooth.characteristic.bearer_technology",
        "org.bluetooth.characteristic.boot_keyboard_input_report",
        "org.bluetooth.characteristic.gap.device_name",
        "org.bluetooth.characteristic.gatt.service_changed",
        "org.bluetooth.characteristic.https_security",
        "org.bluetooth.characteristic.protocol_mode",
        "org.bluetooth.characteristic.uncertainty",
        "org.bluetooth.characteristic.volume_state",
    ]
    results = {name: normalise_path(supplement / f"{name}.yaml", root=ROOT) for name in names}
    assert not any(isinstance(result, Unsupported) for result in results.values())
    device_name = results["org.bluetooth.characteristic.gap.device_name"]
    assert not isinstance(device_name, Unsupported)
    assert device_name.uuid == 0x2A00
    assert device_name.fields[0].wire_type is WireType.UTF8
    assert device_name.fields[0].utf8_capacity == 248
    security = results["org.bluetooth.characteristic.https_security"]
    assert not isinstance(security, Unsupported)
    assert security.fields[0].wire_type is WireType.BOOLEAN8
    technology = results["org.bluetooth.characteristic.bearer_technology"]
    assert not isinstance(technology, Unsupported)
    assert technology.fields[0].enumerators[1].name == "value_3g"
    uncertainty = results["org.bluetooth.characteristic.uncertainty"]
    assert not isinstance(uncertainty, Unsupported)
    assert [field.wire_type for field in uncertainty.fields] == [
        WireType.UINT1,
        WireType.UINT3,
        WireType.UINT3,
        WireType.UINT1,
    ]


def test_cte_minimum_length_uses_five_bits_and_the_specified_interval() -> None:
    name = "org.bluetooth.characteristic.advertising_constant_tone_extension_minimum_length.yaml"
    path = ROOT / "tools/gss_ir/gss_supplement" / name
    result = normalise_path(path, root=ROOT)
    assert not isinstance(result, Unsupported)
    length, reserved = result.fields
    assert (length.wire_type, length.minimum, length.maximum) == (WireType.UINT5, 2, 20)
    assert reserved.wire_type is WireType.UINT3
