"""Unit tests for the matching normaliser module."""

from __future__ import annotations

from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.struct_ref import (
    copied_field_name,
    parse_nested_struct_reference,
    parse_struct_reference,
)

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


def test_struct_reference_allows_a_full_stop_and_a_presence_sentence() -> None:
    sentence = (
        "Refer to Date Time characteristic in \\autoref{sec:org.bluetooth.characteristic.date_time}.\n"
        "Present if bit 1 of Flags field is set to 1"
    )

    assert parse_struct_reference(sentence) == "org.bluetooth.characteristic.date_time"


def test_struct_reference_accepts_a_structure_match_sentence() -> None:
    sentence = (
        "Cooking Appliance's measured temperature in the Cooking Zone.\n"
        "Structure of the field matches the Cooking Temperature characteristic in "
        "\\autoref{sec:org.bluetooth.characteristic.cooking_temperature}."
    )

    assert parse_struct_reference(sentence) == "org.bluetooth.characteristic.cooking_temperature"


def test_struct_reference_reads_the_link_when_the_name_follows_it() -> None:
    sentence = (
        "This field shows the target category to which the command ID applies. "
        "Refer to \\autoref{sec:org.bluetooth.characteristic.alert_category_id}, "
        "Alert Category ID characteristic."
    )

    assert parse_struct_reference(sentence) == "org.bluetooth.characteristic.alert_category_id"


def test_struct_reference_reads_a_parenthetical_link() -> None:
    sentence = (
        "Structure of the field matches the Humidity characteristic "
        "(see \\autoref{sec:org.bluetooth.characteristic.humidity})."
    )

    assert parse_struct_reference(sentence) == "org.bluetooth.characteristic.humidity"


def test_struct_reference_ignores_a_field_table_link() -> None:
    sentence = r"See \autoref{sec:org.bluetooth.characteristic.csc_measurement/field/wheel_revolution_data}"

    result = parse_struct_reference(sentence)

    assert isinstance(result, Unsupported)
    assert result.detail == "struct reference does not name a characteristic"
    assert (
        parse_nested_struct_reference(sentence, "org.bluetooth.characteristic.csc_measurement")
        == "wheel_revolution_data"
    )
    assert parse_nested_struct_reference(sentence, "org.bluetooth.characteristic.csc_feature") is None


def test_struct_reference_rejects_two_characteristics() -> None:
    sentence = (
        "Refer to Date Time characteristic in \\autoref{sec:org.bluetooth.characteristic.date_time}. "
        "Refer to Day of Week characteristic in \\autoref{sec:org.bluetooth.characteristic.day_of_week}."
    )

    result = parse_struct_reference(sentence)

    assert isinstance(result, Unsupported)
    assert result.detail == "struct reference names more than one characteristic"
