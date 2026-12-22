"""Unit tests for C naming and shared-enumeration contracts."""

from __future__ import annotations

import pytest

from tests.unit.support.test_fakes import make_ir_document
from tools.gss_ir.emission.model import EmitError
from tools.gss_ir.emission.names import _enum_names, _enum_type, _pascal, _short_name, _snake_pascal
from tools.gss_ir.v1 import Enumerator, ScalarField, ValueSet, WireType


def test_c_names_normalise_sig_groups_and_camel_case() -> None:
    assert _short_name("org.bluetooth.characteristic.gap.device-name") == "gap_device_name"
    assert _short_name("org.bluetooth.service_data.environmental_sensing_service_data") == (
        "environmental_sensing_service_data"
    )
    assert _short_name("org.bluetooth.ad_type.3d_information_data") == "n3d_information_data"
    assert _pascal("gap_device_name") == "GapDeviceName"
    assert _snake_pascal("GapDeviceName") == "gap_device_name"
    assert _enum_type("battery_level", "BatteryLevel") == "BatteryLevelValue"


def test_identical_enum_tables_share_one_name() -> None:
    enumerators = (Enumerator(name="idle", value=0), Enumerator(name="active", value=1))
    documents = tuple(
        make_ir_document(
            identifier=f"org.bluetooth.characteristic.{name}",
            uuid=uuid,
            fields=(
                ScalarField(
                    name="state",
                    wire_type=WireType.UINT8,
                    minimum=0,
                    maximum=255,
                    enumerators=enumerators,
                    value_set=ValueSet.ENUMERATION,
                ),
            ),
        )
        for name, uuid in (("first", 1), ("second", 2))
    )

    names, shared = _enum_names(documents)

    assert len(set(names.values())) == 1
    assert shared == frozenset(names.values())


def test_public_enum_type_name_uses_characteristic_qualified_name() -> None:
    document = make_ir_document(
        identifier="org.bluetooth.characteristic.imd_status",
        fields=(
            ScalarField(
                name="status",
                wire_type=WireType.UINT8,
                minimum=0,
                maximum=255,
                enumerators=(Enumerator(name="changed", value=1),),
                value_set=ValueSet.ENUMERATION,
            ),
        ),
    )

    names, shared = _enum_names((document,))

    assert names == {("org.bluetooth.characteristic.imd_status", "status"): "btsig_imd_status_status"}
    assert shared == frozenset()


def test_enum_name_collision_is_an_emit_error() -> None:
    documents = (
        make_ir_document(
            identifier="org.bluetooth.characteristic.alpha",
            fields=(
                ScalarField(
                    name="state",
                    wire_type=WireType.UINT8,
                    minimum=0,
                    maximum=255,
                    enumerators=(Enumerator(name="one", value=1),),
                    value_set=ValueSet.ENUMERATION,
                ),
                ScalarField(
                    name="state",
                    wire_type=WireType.UINT8,
                    minimum=0,
                    maximum=255,
                    enumerators=(Enumerator(name="two", value=2),),
                    value_set=ValueSet.ENUMERATION,
                ),
            ),
        ),
    )

    with pytest.raises(EmitError):
        _enum_names(documents)
