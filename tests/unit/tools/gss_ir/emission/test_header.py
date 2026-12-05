"""Unit tests for public C header semantics."""

from tests.unit.support.test_fakes import make_ir_document
from tools.gss_ir.emission.header import _c_header
from tools.gss_ir.emission.layout import _layout
from tools.gss_ir.v1 import ArraySpec, Presence, ScalarField, WireType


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
