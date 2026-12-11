"""Unit tests for public C header semantics."""

from tests.unit.support.test_fakes import make_ir_document
from tools.gss_ir.emission.header import _c_header
from tools.gss_ir.emission.layout import _layout
from tools.gss_ir.v1 import (
    ArraySpec,
    DocumentKind,
    Enumerator,
    IrDocument,
    Presence,
    Provenance,
    ScalarField,
    ValueSet,
    WireType,
)


def test_header_describes_optional_and_counted_members() -> None:
    document = make_ir_document(
        identifier="org.bluetooth.characteristic.sample",
        fields=(
            ScalarField(
                name="codes",
                wire_type=WireType.UINT8,
                minimum=0,
                maximum=255,
                presence=Presence(bit=1, when_set=True),
                array=ArraySpec(minimum=0, capacity=3, count_prefixed=False),
            ),
        ),
    )
    item = _layout(document, {}, frozenset())

    header = _c_header(item, "generate")

    assert "uint16_t count;" in header
    assert "uint8_t data[3];" in header
    assert "member that the leading flags field marks absent is zero after decode" in header
    assert "btsig_decode_sample(" in header
    assert "btsig_encode_sample(" in header


def test_ad_header_exposes_named_bit_array_accessor() -> None:
    identifier = "org.bluetooth.ad_type.flags"
    document = IrDocument(
        schema_version=1,
        identifier=identifier,
        provenance=Provenance(source_path="unit-test", source_identifier=identifier),
        fields=(
            ScalarField(
                name="flags",
                wire_type=WireType.BOOLEAN8,
                minimum=0,
                maximum=255,
                enumerators=(
                    Enumerator(name="limited_discoverable", value=1),
                    Enumerator(name="general_discoverable", value=2),
                ),
                value_set=ValueSet.FLAGS,
                array=ArraySpec(minimum=0, capacity=254),
            ),
        ),
        kind=DocumentKind.AD_TYPE,
        ad_type=0x01,
    )
    item = _layout(document, {(identifier, "flags"): "btsig_flags_value"}, frozenset())

    header = _c_header(item, "generate")

    assert "#define BTSIG_AD_FLAGS_LIMITED_DISCOVERABLE (1U << 0)" in header
    assert "#define BTSIG_AD_FLAGS_LIMITED_DISCOVERABLE_BIT 0U" in header
    assert "btsig_ad_flags_test" in header
    assert "octet = bit / 8U" in header
