"""Unit tests for the matching normaliser module."""

from __future__ import annotations

import pytest
import yaml

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.subbyte import parse_subbyte_size, parse_subbyte_type, subbyte_domain
from tools.gss_ir.v1 import WireType


def test_uint1_and_uint2_share_one_parser() -> None:
    contact = yaml.safe_load(
        r"""
        - field: Contact 0 Status
          type: uint1
          size: "1"
          description: See \autoref{sec:org.bluetooth.characteristic.contact_status_8/field/contact_status}
        """
    )[0]
    button = yaml.safe_load(
        r"""
        - field: Button 0 Status
          type: uint2
          size: "2"
          description: See \autoref{sec:org.bluetooth.characteristic.pushbutton_status_8/field/button_status}
        """
    )[0]
    contact_wire = parse_subbyte_type(contact["type"])
    button_wire = parse_subbyte_type(button["type"])

    assert contact_wire is WireType.UINT1
    assert parse_subbyte_size(str(contact["size"]), contact_wire) == 1
    assert subbyte_domain(contact_wire) == (0, 1)
    assert button_wire is WireType.UINT2
    assert parse_subbyte_size(str(button["size"]), button_wire) == 2
    assert subbyte_domain(button_wire) == (0, 3)
    three = parse_subbyte_type("uint3")
    assert three is WireType.UINT3
    assert parse_subbyte_size("3", three) == 3
    assert subbyte_domain(three) == (0, 7)
    assert parse_subbyte_type("uint8") is None


@pytest.mark.parametrize("bits", range(1, 8))
def test_packed_uint_width(bits: int) -> None:
    wire = parse_subbyte_type(f"uint{bits}")
    assert wire is not None
    assert subbyte_domain(wire) == (0, (1 << bits) - 1)
    assert isinstance(parse_subbyte_size(str(bits + 1), wire), Unsupported)
