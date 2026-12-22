"""Tests for the schema version 1 document."""

from __future__ import annotations

from pathlib import Path

import msgspec
import pytest

from tests.unit.support.test_fakes import make_ir_document
from tools.gss_ir import IrContractError, IrErrorCode, decode_ir, encode_ir
from tools.gss_ir.v1 import (
    DESCRIPTOR_PREFIX,
    SERVICE_DATA_PREFIX,
    DocumentKind,
    Enumerator,
    IrDocument,
    Provenance,
    ScalarField,
    Sentinel,
    SentinelMeaning,
    Transform,
    UnitRef,
    ValueSet,
    WireType,
)

IDENTIFIER = "org.bluetooth.characteristic.contract_fixture"


def test_document_round_trip_is_canonical() -> None:
    encoded = encode_ir(make_ir_document())
    document = decode_ir(encoded, require_canonical=True)

    assert encode_ir(document) == encoded
    assert document.provenance.source_identifier == document.identifier
    assert document.kind is DocumentKind.CHARACTERISTIC
    assert b'"transform"' not in encoded
    assert b'"sentinels"' not in encoded
    assert b'"kind"' not in encoded
    assert b'"ad_type"' not in encoded


def test_unknown_field_is_rejected() -> None:
    encoded = encode_ir(make_ir_document()).replace(b'"uuid":1', b'"uuid":1,"class_name":"Fixture"')

    with pytest.raises(IrContractError) as error:
        decode_ir(encoded)

    assert error.value.code is IrErrorCode.INVALID_SCHEMA


def test_prototype_field_kind_is_rejected() -> None:
    encoded = encode_ir(make_ir_document()).replace(b'"wire_type":"uint8"', b'"wire_type":"uint8","kind":"scalar"')

    with pytest.raises(IrContractError) as error:
        decode_ir(encoded)

    assert error.value.code is IrErrorCode.INVALID_SCHEMA


def test_unknown_version_has_stable_error_code() -> None:
    encoded = encode_ir(make_ir_document()).replace(b'"schema_version":1', b'"schema_version":2')

    with pytest.raises(IrContractError) as error:
        decode_ir(encoded)

    assert error.value.code is IrErrorCode.UNSUPPORTED_VERSION
    assert error.value.detail == "expected schema_version 1, got 2"


def test_noncanonical_json_is_rejected_on_request() -> None:
    encoded = encode_ir(make_ir_document())
    noncanonical = encoded.replace(b'{"schema_version"', b'{\n  "schema_version"', 1)

    with pytest.raises(IrContractError) as error:
        decode_ir(noncanonical, require_canonical=True)

    assert error.value.code is IrErrorCode.NON_CANONICAL


def test_duplicate_field_names_are_rejected() -> None:
    field = ScalarField(name="sample_value", wire_type=WireType.UINT8, minimum=0, maximum=1)
    document = IrDocument(
        schema_version=1,
        identifier=IDENTIFIER,
        uuid=1,
        provenance=Provenance(source_path="contract-test", source_identifier=IDENTIFIER),
        fields=(field, field),
    )

    with pytest.raises(IrContractError) as error:
        encode_ir(document)

    assert error.value.code is IrErrorCode.SEMANTIC_VIOLATION
    assert error.value.detail == "duplicate field name 'sample_value'"


def test_zero_coefficient_fails() -> None:
    document = msgspec.structs.replace(
        make_ir_document(),
        fields=(
            ScalarField(
                name="sample_value",
                wire_type=WireType.SINT16,
                minimum=0,
                maximum=1,
                transform=Transform(coefficient=0),
            ),
        ),
    )

    with pytest.raises(IrContractError) as error:
        encode_ir(document)

    assert error.value.detail == "sample_value: transform coefficient must not be zero"


def test_provenance_identifier_must_match_document() -> None:
    document = msgspec.structs.replace(
        make_ir_document(),
        provenance=Provenance(
            source_path="contract-test",
            source_identifier="org.bluetooth.characteristic.other_fixture",
        ),
    )

    with pytest.raises(IrContractError) as error:
        encode_ir(document)

    assert error.value.detail == "provenance source_identifier must match document identifier"


def test_minimum_above_maximum_is_rejected() -> None:
    document = msgspec.structs.replace(
        make_ir_document(),
        fields=(ScalarField(name="sample_value", wire_type=WireType.UINT8, minimum=2, maximum=1),),
    )

    with pytest.raises(IrContractError) as error:
        encode_ir(document)

    assert error.value.detail == "sample_value: minimum exceeds maximum"


def test_transform_and_sentinel_round_trip() -> None:
    document = msgspec.structs.replace(
        make_ir_document(),
        fields=(
            ScalarField(
                name="sample_value",
                wire_type=WireType.SINT16,
                minimum=-10,
                maximum=10,
                transform=Transform(decimal_exponent=-2),
                unit=UnitRef(identifier="org.bluetooth.unit.percentage", uuid=0x27AD),
                sentinels=(Sentinel(raw_value=-32768, meaning=SentinelMeaning.NOT_KNOWN),),
            ),
        ),
    )

    assert decode_ir(encode_ir(document), require_canonical=True) == document


def test_flag_that_is_not_one_bit_is_rejected() -> None:
    document = msgspec.structs.replace(
        make_ir_document(),
        fields=(
            ScalarField(
                name="sample_value",
                wire_type=WireType.UINT8,
                minimum=0,
                maximum=255,
                enumerators=(Enumerator(name="both", value=3),),
                value_set=ValueSet.FLAGS,
            ),
        ),
    )

    with pytest.raises(IrContractError) as error:
        encode_ir(document)

    assert error.value.code is IrErrorCode.SEMANTIC_VIOLATION


def test_service_data_remainder_kind_round_trips_and_rejects_characteristic_prefix() -> None:
    identifier = f"{SERVICE_DATA_PREFIX}environmental_sensing_service_data"
    document = IrDocument(
        schema_version=1,
        identifier=identifier,
        uuid=0x181A,
        provenance=Provenance(source_path="contract-test", source_identifier=identifier),
        fields=(ScalarField(name="change_index", wire_type=WireType.UINT16, minimum=0, maximum=65535),),
        kind=DocumentKind.SERVICE_DATA_REMAINDER,
    )

    encoded = encode_ir(document)
    assert decode_ir(encoded, require_canonical=True) == document
    assert b'"kind":"service_data_remainder"' in encoded

    with pytest.raises(IrContractError, match="Service Data remainder prefix"):
        encode_ir(
            IrDocument(
                schema_version=1,
                identifier="org.bluetooth.characteristic.change_index",
                uuid=0x181A,
                provenance=Provenance(
                    source_path="contract-test",
                    source_identifier="org.bluetooth.characteristic.change_index",
                ),
                fields=document.fields,
                kind=DocumentKind.SERVICE_DATA_REMAINDER,
            )
        )


def test_gatt_descriptor_kind_round_trips_and_rejects_characteristic_prefix() -> None:
    identifier = f"{DESCRIPTOR_PREFIX}es_measurement"
    document = IrDocument(
        schema_version=1,
        identifier=identifier,
        uuid=0x290C,
        provenance=Provenance(source_path="contract-test", source_identifier=identifier),
        fields=(ScalarField(name="flags", wire_type=WireType.UINT16, minimum=0, maximum=0),),
        kind=DocumentKind.GATT_DESCRIPTOR,
    )

    encoded = encode_ir(document)
    assert decode_ir(encoded, require_canonical=True) == document
    assert b'"kind":"gatt_descriptor"' in encoded

    with pytest.raises(IrContractError, match="descriptor prefix"):
        encode_ir(
            IrDocument(
                schema_version=1,
                identifier="org.bluetooth.characteristic.es_measurement",
                uuid=0x290C,
                provenance=Provenance(
                    source_path="contract-test",
                    source_identifier="org.bluetooth.characteristic.es_measurement",
                ),
                fields=document.fields,
                kind=DocumentKind.GATT_DESCRIPTOR,
            )
        )


def test_checked_in_characteristic_ir_stays_canonical() -> None:
    directory = Path(__file__).resolve().parents[4] / "generated/ir/1"
    paths = sorted(directory.glob("org.bluetooth.characteristic.*.json"))

    assert paths
    for path in paths:
        data = path.read_bytes()
        assert encode_ir(decode_ir(data)) == data
