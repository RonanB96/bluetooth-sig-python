"""Unit tests for the matching normaliser module."""

from __future__ import annotations

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.struct_ref import copied_field_name, parse_struct_reference

TEMPERATURE = "org.bluetooth.characteristic.temperature"


def test_struct_reference_names_temperature() -> None:
    sentence = r"Refer to Temperature characteristic in \autoref{sec:org.bluetooth.characteristic.temperature}"

    assert parse_struct_reference(sentence) == TEMPERATURE
    assert copied_field_name("Minimum Temperature", TEMPERATURE) == "minimum"
    assert copied_field_name("Maximum Temperature", TEMPERATURE) == "maximum"


def test_struct_reference_rejects_other_prose() -> None:
    result = parse_struct_reference("See the Temperature characteristic.")

    assert isinstance(result, Unsupported)
    assert result.rule == "struct_ref"
