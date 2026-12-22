"""Tests for generated characteristic UUID dispatch emission."""

from __future__ import annotations

from types import SimpleNamespace

from tools.gss_ir.emission.characteristic_dispatch import dispatch_files

COMMAND = "python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json"


def test_dispatch_emission_is_sorted_generic_and_kconfig_gated() -> None:
    items = (
        SimpleNamespace(uuid=0x2A6F, name="humidity"),
        SimpleNamespace(uuid=0x2A6E, name="temperature"),
        SimpleNamespace(uuid=0x2A19, name="battery_level"),
        SimpleNamespace(uuid=0x2A6D, name="pressure"),
        SimpleNamespace(uuid=0x2B8C, name="co2_concentration"),
        SimpleNamespace(uuid=0x2BE7, name="voc_concentration"),
    )
    first = dispatch_files(items, COMMAND)
    second = dispatch_files(items, COMMAND)
    header = first[
        "btsig/generated/characteristic_dispatch/include/btsig/characteristic_dispatch/characteristic_dispatch.h"
    ]
    source = first["btsig/generated/characteristic_dispatch/src/characteristic_dispatch.c"]
    cmake = first["btsig/generated/characteristic_dispatch/CMakeLists.txt"]

    assert first == second
    assert "btsig_characteristic_descriptor_for_uuid" in header
    assert "BTSIG_UNKNOWN_UUID" in header
    assert source.index("0x2A19") < source.index("0x2A6D") < source.index("0x2A6E")
    assert source.index("0x2A6E") < source.index("0x2A6F") < source.index("0x2B8C") < source.index("0x2BE7")
    assert "temperature_descriptor" in source
    assert "#ifdef CONFIG_BTSIG_CHAR_TEMPERATURE" in source
    assert "switch" not in source
    assert "temperature" in cmake
    assert "CONFIG_BTSIG_CHAR_${btsig_dispatch_upper}" in cmake
    assert "target_compile_definitions" in cmake
