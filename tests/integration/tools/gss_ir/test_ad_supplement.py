"""Contract tests for the checked-in advertising-data supplement documents."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from tools.gss_ir.normalise.ad import iter_ad_type_paths, normalise_ad_path
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.v1 import (
    WIRE_SIZE_BYTES,
    DocumentKind,
    IrDocument,
    SentinelMeaning,
    Transform,
    ValueSet,
    WireType,
)

ROOT = Path(__file__).resolve().parents[4]

_FIXED_LAYOUTS = {
    "org.bluetooth.ad_type.advertising_interval": (
        0x1A,
        (("advertising_interval", WireType.UINT16, 0, 0xFFFF),),
    ),
    "org.bluetooth.ad_type.appearance": (
        0x19,
        (("appearance", WireType.UINT16, 0, 0xFFFF),),
    ),
    "org.bluetooth.ad_type.class_of_device": (
        0x0D,
        (
            ("class_of_device", WireType.BOOLEAN24, 0, 0xFFFFFF),
            ("class_of_device_reserved_0", WireType.UINT8, 0, 0x03),
            ("minor_or_subminor_device_class", WireType.UINT8, 0, 0x3F),
            ("major_device_class", WireType.UINT8, 0, 0x1F),
            ("class_of_device_reserved_15", WireType.UINT8, 0, 0x01),
        ),
    ),
    "org.bluetooth.ad_type.le_bluetooth_device_address": (
        0x1B,
        (
            ("device_address", WireType.UINT48, 0, 0xFFFFFFFFFFFF),
            ("address_type", WireType.BOOLEAN8, 0, 1),
        ),
    ),
    "org.bluetooth.ad_type.le_role": (
        0x1C,
        (("le_role", WireType.UINT8, 0, 0x03),),
    ),
    "org.bluetooth.ad_type.le_secure_connections_confirmation_value": (
        0x22,
        (("le_secure_connections_confirmation_value", WireType.UINT128, 0, (1 << 128) - 1),),
    ),
    "org.bluetooth.ad_type.le_secure_connections_random_value": (
        0x23,
        (("le_secure_connections_random_value", WireType.UINT128, 0, (1 << 128) - 1),),
    ),
    "org.bluetooth.ad_type.peripheral_connection_interval_range": (
        0x12,
        (
            ("connection_interval_minimum", WireType.UINT16, 0x0006, 0x0C80),
            ("connection_interval_maximum", WireType.UINT16, 0x0006, 0x0C80),
        ),
    ),
    "org.bluetooth.ad_type.periodic_advertising_response_timing_information": (
        0x32,
        (
            ("response_access_address", WireType.UINT32, 0, 0xFFFFFFFF),
            ("number_of_subevents", WireType.UINT8, 1, 0x80),
            ("subevent_interval", WireType.UINT8, 0x06, 0xFF),
            ("response_slot_delay", WireType.UINT8, 0x01, 0xFE),
            ("response_slot_spacing", WireType.UINT8, 0x02, 0xFF),
        ),
    ),
    "org.bluetooth.ad_type.security_manager_oob_flags": (
        0x11,
        (("security_manager_out_of_band_flags", WireType.BOOLEAN8, 0, 0xFF),),
    ),
    "org.bluetooth.ad_type.security_manager_tk_value": (
        0x10,
        (("security_manager_tk_value", WireType.UINT128, 0, (1 << 128) - 1),),
    ),
    "org.bluetooth.ad_type.simple_pairing_hash_c_192": (
        0x0E,
        (("simple_pairing_hash_c_192", WireType.UINT128, 0, (1 << 128) - 1),),
    ),
    "org.bluetooth.ad_type.simple_pairing_hash_c_256": (
        0x1D,
        (("simple_pairing_hash_c_256", WireType.UINT128, 0, (1 << 128) - 1),),
    ),
    "org.bluetooth.ad_type.simple_pairing_randomizer_r_192": (
        0x0F,
        (("simple_pairing_randomizer_r_192", WireType.UINT128, 0, (1 << 128) - 1),),
    ),
    "org.bluetooth.ad_type.simple_pairing_randomizer_r_256": (
        0x1E,
        (("simple_pairing_randomizer_r_256", WireType.UINT128, 0, (1 << 128) - 1),),
    ),
    "org.bluetooth.ad_type.tx_power_level": (
        0x0A,
        (("tx_power_level", WireType.SINT8, -127, 127),),
    ),
}

_OPAQUE_16_OCTET_VALUES = (
    "org.bluetooth.ad_type.security_manager_tk_value",
    "org.bluetooth.ad_type.simple_pairing_hash_c_192",
    "org.bluetooth.ad_type.simple_pairing_randomizer_r_192",
    "org.bluetooth.ad_type.simple_pairing_hash_c_256",
    "org.bluetooth.ad_type.simple_pairing_randomizer_r_256",
    "org.bluetooth.ad_type.le_secure_connections_confirmation_value",
    "org.bluetooth.ad_type.le_secure_connections_random_value",
)


def _documents() -> dict[str, IrDocument]:
    documents: dict[str, IrDocument] = {}
    for path in iter_ad_type_paths(ROOT):
        result = normalise_ad_path(path, root=ROOT)
        assert not isinstance(result, Unsupported), (path, result)
        documents[result.identifier] = result
    return documents


def test_checked_in_ad_documents_match_exact_fixed_layouts() -> None:
    documents = _documents()

    assert set(documents) == set(_FIXED_LAYOUTS)
    for identifier, result in documents.items():
        expected_value, expected_fields = _FIXED_LAYOUTS[identifier]
        assert result.kind is DocumentKind.AD_TYPE
        assert result.ad_type == expected_value
        assert result.uuid is None
        assert (
            tuple((field.name, field.wire_type, field.minimum, field.maximum) for field in result.fields)
            == expected_fields
        )
        physical_width = sum(WIRE_SIZE_BYTES[field.wire_type] for field in result.fields if field.bit_width == 0)
        expected_width = (
            WIRE_SIZE_BYTES[WireType.BOOLEAN24]
            if expected_value == 0x0D
            else sum(WIRE_SIZE_BYTES[item[1]] for item in expected_fields)
        )
        assert physical_width == expected_width


def test_common_ad_wire_semantics() -> None:
    documents = _documents()

    interval = documents["org.bluetooth.ad_type.advertising_interval"].fields[0]
    assert interval.transform == Transform(coefficient=5, binary_exponent=-3)

    address = documents["org.bluetooth.ad_type.le_bluetooth_device_address"].fields
    assert [WIRE_SIZE_BYTES[field.wire_type] for field in address] == [6, 1]
    assert [(item.name, item.value) for item in address[1].enumerators] == [
        ("public_device_address", 0),
        ("random_device_address", 1),
    ]

    oob_flags = documents["org.bluetooth.ad_type.security_manager_oob_flags"].fields[0]
    assert [(item.value) for item in oob_flags.enumerators] == [0x01, 0x02, 0x04, 0x08]

    role = documents["org.bluetooth.ad_type.le_role"].fields[0]
    assert [item.value for item in role.enumerators] == [0, 1, 2, 3]
    assert role.minimum == 0 and role.maximum == 3
    assert documents["org.bluetooth.ad_type.tx_power_level"].fields[0].minimum == -127

    for identifier in _OPAQUE_16_OCTET_VALUES:
        field = documents[identifier].fields[0]
        assert WIRE_SIZE_BYTES[field.wire_type] == 16
        assert (field.minimum, field.maximum) == (0, (1 << 128) - 1)
        assert field.transform is None
        assert not field.enumerators
        assert not field.sentinels


def test_connection_interval_and_timing_semantics() -> None:
    documents = _documents()

    connection = documents["org.bluetooth.ad_type.peripheral_connection_interval_range"].fields
    assert all(field.transform == Transform(coefficient=5, binary_exponent=-2) for field in connection)
    assert all(
        field.sentinels[0].raw_value == 0xFFFF and field.sentinels[0].meaning is SentinelMeaning.NOT_CONFIGURED
        for field in connection
    )
    assert "greater than or equal" in connection[1].description.casefold()

    timing = documents["org.bluetooth.ad_type.periodic_advertising_response_timing_information"].fields
    assert [field.transform for field in timing[2:]] == [
        Transform(coefficient=5, binary_exponent=-2),
        Transform(coefficient=5, binary_exponent=-2),
        Transform(coefficient=1, binary_exponent=-3),
    ]
    assert "ignored when number of subevents is 1" in timing[2].description.casefold()


def test_class_of_device_bits_and_major_classes() -> None:
    fields = _documents()["org.bluetooth.ad_type.class_of_device"].fields

    assert fields[0].value_set is ValueSet.FLAGS
    assert [(field.name, field.bit_offset, field.bit_width) for field in fields[1:]] == [
        ("class_of_device_reserved_0", 0, 2),
        ("minor_or_subminor_device_class", 2, 6),
        ("major_device_class", 8, 5),
        ("class_of_device_reserved_15", 15, 1),
    ]
    assert [item.value for item in fields[3].enumerators] == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 31]
    assert [item.value for item in fields[0].enumerators] == [1 << bit for bit in range(13, 24) if bit != 15]


def test_appearance_enumerates_every_assigned_value() -> None:
    result = _documents()["org.bluetooth.ad_type.appearance"].fields[0]
    source = yaml.safe_load(
        (ROOT / "bluetooth_sig/assigned_numbers/core/appearance_values.yaml").read_text(encoding="utf-8")
    )

    expected = set()
    for entry in source["appearance_values"]:
        category = int(entry["category"])
        expected.add(category << 6)
        expected.update((category << 6) | int(subcategory["value"]) for subcategory in entry.get("subcategory", ()))

    assert result.value_set is ValueSet.ENUMERATION
    assert {item.value for item in result.enumerators} == expected


def test_ad_documents_are_standalone_and_deferred_rules_are_visible() -> None:
    delegated = (
        "format defined in",
        "defined elsewhere",
        "specified in",
        "same format",
        "\\autoref",
        "see ",
    )
    paths = iter_ad_type_paths(ROOT)
    for path in paths:
        prose = "\n".join(
            line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#")
        ).casefold()
        assert not any(phrase in prose for phrase in delegated), path

    policy = json.loads((ROOT / "tools/gss_ir/ad_supplement/deferred-validation.json").read_text(encoding="utf-8"))
    deferred = {item["identifier"] for item in policy["deferred_validation"]}
    assert deferred == {
        "org.bluetooth.ad_type.class_of_device",
        "org.bluetooth.ad_type.peripheral_connection_interval_range",
        "org.bluetooth.ad_type.appearance",
        "org.bluetooth.ad_type.periodic_advertising_response_timing_information",
    }
    assert deferred.issubset(path.stem for path in paths)
