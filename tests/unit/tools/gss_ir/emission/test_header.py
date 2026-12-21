"""Unit tests for public C header semantics."""

from tests.unit.support.test_fakes import make_ir_document
from tools.gss_ir.emission.encode_api import sentinel_encode_needs_value
from tools.gss_ir.emission.header import _c_header
from tools.gss_ir.emission.layout import _layout
from tools.gss_ir.emission.names import _enum_names
from tools.gss_ir.normalise import Unsupported, normalise_identifier
from tools.gss_ir.v1 import (
    ArraySpec,
    DocumentKind,
    Enumerator,
    IrDocument,
    Presence,
    Provenance,
    ScalarField,
    Sentinel,
    SentinelMeaning,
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
    assert "btsig_characteristic_descriptor_sample(" in header
    assert "btsig_encode_sample(" in header
    assert "btsig_encode_sentinel_sample(" not in header
    assert "btsig_status status" not in header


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
    assert "const btsig_flags* value, uint8_t* out, size_t out_size, size_t* written" in header


def test_header_omits_unused_sentinel_value() -> None:
    document = make_ir_document(
        identifier="org.bluetooth.characteristic.sample",
        fields=(
            ScalarField(
                name="sample_value",
                wire_type=WireType.UINT8,
                minimum=0,
                maximum=254,
                sentinels=(Sentinel(raw_value=255, meaning=SentinelMeaning.NOT_KNOWN),),
            ),
        ),
    )
    header = _c_header(_layout(document, {}, frozenset()), "generate")

    assert "btsig_error btsig_encode_sample(\n    const btsig_sample* value, uint8_t* out" in header
    assert "btsig_error btsig_encode_sentinel_sample(\n    btsig_status status, uint8_t* out" in header
    encode_decl = "const btsig_sample* value, uint8_t* out, size_t out_size, size_t* written);"
    sentinel_brief = "@brief Encode a declared sentinel"
    assert encode_decl in header
    assert header.index(encode_decl) < header.index(sentinel_brief)


def test_header_keeps_sentinel_value_when_a_field_stays_a_measurement() -> None:
    document = make_ir_document(
        identifier="org.bluetooth.characteristic.sample",
        fields=(
            ScalarField(
                name="year",
                wire_type=WireType.UINT16,
                minimum=0,
                maximum=9999,
                sentinels=(Sentinel(raw_value=0, meaning=SentinelMeaning.NOT_KNOWN),),
            ),
            ScalarField(name="month", wire_type=WireType.UINT8, minimum=1, maximum=12),
        ),
    )
    header = _c_header(_layout(document, {}, frozenset()), "generate")

    assert (
        "btsig_error btsig_encode_sentinel_sample(\n    btsig_status status, const btsig_sample* value, uint8_t* out"
    ) in header


def _sentinel_declaration_takes_value(header: str, name: str) -> bool:
    marker = f"btsig_error btsig_encode_sentinel_{name}(\n"
    start = header.index(marker)
    end = header.index(");", start)
    return "* value" in header[start:end]


def test_sentinel_signature_matches_needs_value_for_pure_mixed_and_date_of_birth() -> None:
    pure = _layout(
        make_ir_document(
            identifier="org.bluetooth.characteristic.sample",
            fields=(
                ScalarField(
                    name="sample_value",
                    wire_type=WireType.UINT8,
                    minimum=0,
                    maximum=254,
                    sentinels=(Sentinel(raw_value=255, meaning=SentinelMeaning.NOT_KNOWN),),
                ),
            ),
        ),
        {},
        frozenset(),
    )
    mixed = _layout(
        make_ir_document(
            identifier="org.bluetooth.characteristic.sample",
            fields=(
                ScalarField(
                    name="year",
                    wire_type=WireType.UINT16,
                    minimum=0,
                    maximum=9999,
                    sentinels=(Sentinel(raw_value=0, meaning=SentinelMeaning.NOT_KNOWN),),
                ),
                ScalarField(name="month", wire_type=WireType.UINT8, minimum=1, maximum=12),
            ),
        ),
        {},
        frozenset(),
    )
    dob_document = normalise_identifier("org.bluetooth.characteristic.date_of_birth")
    assert not isinstance(dob_document, Unsupported)
    enum_names, shared_enums = _enum_names((dob_document,))
    date_of_birth = _layout(dob_document, enum_names, shared_enums)

    cases = (
        (pure, "sample", False),
        (mixed, "sample", True),
        (date_of_birth, "date_of_birth", True),
    )
    for item, name, expected in cases:
        assert sentinel_encode_needs_value(item) is expected
        header = _c_header(item, "generate")
        assert _sentinel_declaration_takes_value(header, name) is expected
