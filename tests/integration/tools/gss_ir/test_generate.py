"""Generator, emitter, and corpus classification."""

from __future__ import annotations

import json
from pathlib import Path

from tools.gss_ir.emit_cpp import emit_advertising, emit_characteristics, wire_domain
from tools.gss_ir.generate import generate_characteristics
from tools.gss_ir.normalise import Unsupported, iter_characteristic_paths, normalise_identifier, normalise_path
from tools.gss_ir.normalise.special_cases import special_cases
from tools.gss_ir.normalise.wire_type import integer_domain
from tools.gss_ir.v1 import SentinelMeaning, ValueSet, WireType, decode_ir, encode_ir

ROOT = Path(__file__).resolve().parents[4]
CHARACTERISTICS = ROOT / "tools/gss_ir/characteristics.json"
SPECIAL_CASES = ROOT / "tools/gss_ir/special_cases.json"
_SPECIAL_CASE_RULES = {
    "org.bluetooth.characteristic.acs_data_out_indicate": "struct_ref",
    "org.bluetooth.characteristic.active_preset_index": "sentinel",
    "org.bluetooth.characteristic.altitude": "sentinel",
    "org.bluetooth.characteristic.battery_time_status": "sentinel",
    "org.bluetooth.characteristic.blood_pressure_record": "wire_type",
    "org.bluetooth.characteristic.body_composition_measurement": "named_values",
    "org.bluetooth.characteristic.boot_keyboard_output_report": "named_values",
    "org.bluetooth.characteristic.boot_mouse_input_report": "named_values",
    "org.bluetooth.characteristic.cgm_measurement": "wire_type",
    "org.bluetooth.characteristic.chromaticity_coordinate": "range",
    "org.bluetooth.characteristic.cooking_conditions": "characteristic_uuid",
    "org.bluetooth.characteristic.cooking_zone_perceived_power": "characteristic_uuid",
    "org.bluetooth.characteristic.cosine_of_the_angle": "range",
    "org.bluetooth.characteristic.cycling_power_vector": "array",
    "org.bluetooth.characteristic.device_time_feature": "sentinel",
    "org.bluetooth.characteristic.enhanced_blood_pressure_measurement": "struct_ref",
    "org.bluetooth.characteristic.fitness_machine_control_point": "struct_ref",
    "org.bluetooth.characteristic.floor_number": "sentinel",
    "org.bluetooth.characteristic.glucose_measurement_context": "presence",
    "org.bluetooth.characteristic.health_sensor_features": "presence",
    "org.bluetooth.characteristic.hid_iso_properties": "struct_ref",
    "org.bluetooth.characteristic.idd_features": "sentinel",
    "org.bluetooth.characteristic.idd_record_access_control_point": "named_values",
    "org.bluetooth.characteristic.ieee_11073-20601_regulatory_certification_data_list": "struct_ref",
    "org.bluetooth.characteristic.live_health_observations": "presence",
    "org.bluetooth.characteristic.physical_activity_monitor_features": "wire_type",
    "org.bluetooth.characteristic.physical_activity_session_descriptor": "presence",
    "org.bluetooth.characteristic.rc_feature": "sentinel",
    "org.bluetooth.characteristic.record_access_control_point": "named_values",
    "org.bluetooth.characteristic.registered_user": "presence",
    "org.bluetooth.characteristic.seeking_speed": "sentinel",
    "org.bluetooth.characteristic.temperature_type": "named_values",
    "org.bluetooth.characteristic.time_exponential_8": "range",
    "org.bluetooth.characteristic.volume_flow": "range",
    "org.bluetooth.characteristic.weight_measurement": "sentinel",
}
# These share a signature with another characteristic, so they are not one-offs, and they stay unsupported.
_SHARED_UNSUPPORTED = {
    "org.bluetooth.characteristic.acs_control_point": "struct_ref",
    "org.bluetooth.characteristic.bss_control_point": "fixed_size",
    "org.bluetooth.characteristic.bss_response": "fixed_size",
    "org.bluetooth.characteristic.cooking_zone_actual_cooking_conditions": "struct_ref",
    "org.bluetooth.characteristic.cooking_zone_capabilities": "struct_ref",
    "org.bluetooth.characteristic.cooking_zone_desired_cooking_conditions": "struct_ref",
    "org.bluetooth.characteristic.cycling_power_measurement": "wire_type",
    "org.bluetooth.characteristic.esl_sensor_information": "struct_ref",
    "org.bluetooth.characteristic.glucose_measurement": "unit",
    "org.bluetooth.characteristic.idd_annunciation_status": "presence",
    "org.bluetooth.characteristic.intermediate_temperature": "format_ref",
    "org.bluetooth.characteristic.new_alert": "utf8",
    "org.bluetooth.characteristic.rc_settings": "presence",
    "org.bluetooth.characteristic.tds_control_point": "struct_ref",
    "org.bluetooth.characteristic.temperature_measurement": "format_ref",
    "org.bluetooth.characteristic.time_change_log_data": "fixed_size",
    "org.bluetooth.characteristic.tire_pressure": "wire_type",
    "org.bluetooth.characteristic.udi_for_medical_devices": "presence",
}
_PACKED_REMAINDERS = {
    "blood_pressure_record": ("wire_type", "unsupported wire type 'Determined by UUID'"),
    "cycling_power_vector": (
        "array",
        "Instantaneous Torque Magnitude Array: transformed or sentinel elements",
    ),
}


def test_date_time_reference_copies_each_fixed_width_member() -> None:
    created = normalise_identifier("org.bluetooth.characteristic.object_first-created")
    measured = normalise_identifier("org.bluetooth.characteristic.temperature_measurement")

    assert not isinstance(created, Unsupported)
    assert [field.name for field in created.fields] == [
        "object_first_created_year",
        "object_first_created_month",
        "object_first_created_day",
        "object_first_created_hours",
        "object_first_created_minutes",
        "object_first_created_seconds",
    ]
    assert created.fields[0].minimum == 1582
    assert created.fields[0].maximum == 9999
    assert [(field.minimum, field.maximum) for field in created.fields[1:]] == [
        (1, 12),
        (1, 31),
        (0, 23),
        (0, 59),
        (0, 59),
    ]
    assert [field.sentinels[0].raw_value for field in created.fields[:3]] == [0, 0, 0]
    assert all(field.sentinels[0].meaning is SentinelMeaning.NOT_KNOWN for field in created.fields[:3])
    assert all(not field.sentinels for field in created.fields[3:])
    located = normalise_identifier("org.bluetooth.characteristic.location_and_speed")
    assert not isinstance(located, Unsupported)
    stamp = [field for field in located.fields if field.name.startswith("utc_time_")]
    assert [field.name for field in stamp] == [
        "utc_time_year",
        "utc_time_month",
        "utc_time_day",
        "utc_time_hours",
        "utc_time_minutes",
        "utc_time_seconds",
    ]
    assert all(field.presence is not None and field.presence.bit == 6 and field.presence.when_set for field in stamp)
    assert isinstance(measured, Unsupported)
    assert measured.rule == "format_ref"
    assert "temperature_type" in measured.detail


def test_body_sensor_location_is_an_enumeration() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.body_sensor_location")

    assert not isinstance(result, Unsupported)
    field = result.fields[0]
    assert field.value_set is ValueSet.ENUMERATION
    assert ("chest", 1) in {(item.name, item.value) for item in field.enumerators}
    assert all(item.value <= 6 for item in field.enumerators)


def test_temperature_type_dangling_table_reference_is_rejected() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.temperature_type")

    assert isinstance(result, Unsupported)
    assert result.rule == "named_values"
    assert result.detail == (
        "missing value table org.bluetooth.characteristic.temperature_type/field/temperature_text_description"
    )


def test_glucose_feature_bits_are_single_bit_flags() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.glucose_feature")

    assert not isinstance(result, Unsupported)
    field = result.fields[0]
    assert field.value_set is ValueSet.FLAGS
    assert field.minimum == 0
    assert field.maximum == 0xFFFF
    masks = {item.value for item in field.enumerators}
    assert 1 in masks
    assert all(mask & (mask - 1) == 0 for mask in masks)
    assert all(mask < (1 << 11) for mask in masks)


def test_packed_bit_group_is_a_named_slice() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.weight_scale_feature")

    assert not isinstance(result, Unsupported)
    assert len(result.fields) == 4
    group = result.fields[1]
    assert group.name == "weight_measurement_resolution"
    assert group.bit_offset == 3
    assert group.bit_width == 4
    assert group.value_set is ValueSet.ENUMERATION
    assert [item.value for item in group.enumerators] == list(range(8))


def test_nested_and_inline_grammar_supports_the_remaining_scalar_layouts() -> None:
    csc = normalise_identifier("org.bluetooth.characteristic.csc_measurement")
    cgm = normalise_identifier("org.bluetooth.characteristic.cgm_feature")
    current = normalise_identifier("org.bluetooth.characteristic.current_time")
    weekday = normalise_identifier("org.bluetooth.characteristic.day_of_week")
    position = normalise_identifier("org.bluetooth.characteristic.track_position")
    first_use = normalise_identifier("org.bluetooth.characteristic.first_use_date")
    preferred = normalise_identifier("org.bluetooth.characteristic.gap.peripheral_preferred_connection_parameters")

    assert not isinstance(csc, Unsupported)
    assert [field.name for field in csc.fields][-4:] == [
        "wheel_revolution_data_cumulative_wheel_revolutions",
        "wheel_revolution_data_last_wheel_event_time",
        "crank_revolution_data_cumulative_crank_revolutions",
        "crank_revolution_data_last_crank_event_time",
    ]
    assert csc.fields[2].presence is not None and csc.fields[2].presence.bit == 0
    assert csc.fields[4].presence is not None and csc.fields[4].presence.bit == 1
    assert not isinstance(cgm, Unsupported)
    assert cgm.fields[2].name == "cgm_type_sample_location_type"
    assert cgm.fields[2].wire_type is WireType.UINT4
    assert cgm.fields[3].name == "cgm_type_sample_location_sample_location"
    assert not isinstance(current, Unsupported)
    reason = next(field for field in current.fields if field.name == "adjust_reason")
    assert reason.value_set is ValueSet.FLAGS
    assert [item.value for item in reason.enumerators] == [1, 2, 4, 8]
    assert not isinstance(weekday, Unsupported)
    assert weekday.fields[0].value_set is ValueSet.ENUMERATION
    assert [item.value for item in weekday.fields[0].enumerators] == list(range(8))
    assert not isinstance(position, Unsupported)
    assert position.fields[0].sentinels[0].raw_value == -1
    assert position.fields[0].sentinels[0].meaning is SentinelMeaning.NOT_AVAILABLE
    assert not isinstance(first_use, Unsupported)
    assert first_use.fields[0].sentinels[0].meaning is SentinelMeaning.NOT_CONFIGURED
    assert not isinstance(preferred, Unsupported)
    assert all(field.sentinels[0].raw_value == 0xFFFF for field in preferred.fields)
    assert all(field.sentinels[0].meaning is SentinelMeaning.NOT_CONFIGURED for field in preferred.fields)


def test_glucose_feature_keeps_reserved_bits_in_a_small_integer() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.glucose_feature")

    assert not isinstance(result, Unsupported)
    assert len(result.fields) == 2
    field = result.fields[0]
    assert field.wire_type is WireType.BOOLEAN16
    assert field.value_set is ValueSet.FLAGS
    assert field.minimum == 0
    assert field.maximum == 0xFFFF
    reserved = result.fields[1]
    assert reserved.name == "glucose_feature_reserved"
    assert reserved.wire_type is WireType.UINT8
    assert reserved.bit_offset == 11
    assert reserved.bit_width == 5
    assert reserved.minimum == 0
    assert reserved.maximum == 31
    assert reserved.value_set is None


def test_packed_word_remainders_stop_on_later_capabilities() -> None:
    for name, (rule, detail) in _PACKED_REMAINDERS.items():
        result = normalise_identifier(f"org.bluetooth.characteristic.{name}")
        assert isinstance(result, Unsupported)
        assert result.rule == rule
        assert result.detail == detail


def test_concentration_sentinels_keep_or_greater_and_not_known() -> None:
    for identifier, field_name, unit in (
        ("org.bluetooth.characteristic.co2_concentration", "co2_concentration", "org.bluetooth.unit.ppm"),
        ("org.bluetooth.characteristic.voc_concentration", "voc_concentration", "org.bluetooth.unit.ppb"),
    ):
        result = normalise_identifier(identifier)
        assert not isinstance(result, Unsupported)
        field = result.fields[0]
        assert field.name == field_name
        assert field.wire_type is WireType.UINT16
        assert (field.minimum, field.maximum) == (0, 65533)
        assert field.unit is not None and field.unit.identifier == unit
        assert [(item.raw_value, item.meaning) for item in field.sentinels] == [
            (0xFFFE, SentinelMeaning.OR_GREATER),
            (0xFFFF, SentinelMeaning.NOT_KNOWN),
        ]


def test_time_zone_keeps_the_unknown_offset_outside_the_stated_range() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.time_zone")

    assert not isinstance(result, Unsupported)
    field = result.fields[0]
    assert (field.minimum, field.maximum) == (-48, 56)
    assert len(field.sentinels) == 1
    assert field.sentinels[0].raw_value == -128
    assert field.sentinels[0].meaning is SentinelMeaning.NOT_KNOWN


def test_time_accuracy_keeps_raw_steps_inside_the_wire() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.time_accuracy")

    assert not isinstance(result, Unsupported)
    field = result.fields[0]
    assert (field.minimum, field.maximum) == (0, 255)
    assert field.transform is not None
    assert field.transform.binary_exponent == -3


def test_integer_with_no_stated_range_takes_the_full_wire_domain() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.aerobic_heart_rate_lower_limit")

    assert not isinstance(result, Unsupported)
    field = result.fields[0]
    assert (field.minimum, field.maximum) == integer_domain(WireType.UINT8) == (0, 255)


def test_full_uint64_domain_stores_no_range(tmp_path: Path) -> None:
    generate_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    emitted = emit_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)

    source = next(data for path, data in emitted.items() if path.endswith("/system_id/src/system_id.c")).decode()
    assert "BTSIG_CONCERN_RANGE" not in source
    assert wire_domain(WireType.UINT64) == (0, 2**63 - 1)


def test_last_name_is_a_variable_utf8_value() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.last_name")

    assert not isinstance(result, Unsupported)
    assert len(result.fields) == 1
    field = result.fields[0]
    assert field.wire_type is WireType.UTF8
    assert field.utf8_capacity is None
    assert field.minimum == 0
    assert field.maximum == 0


def test_fixed_string_capacity_is_the_type_parameter() -> None:
    eight = normalise_identifier("org.bluetooth.characteristic.fixed_string_8")
    sixteen = normalise_identifier("org.bluetooth.characteristic.fixed_string_16")

    assert not isinstance(eight, Unsupported)
    assert eight.fields[0].utf8_capacity == 8
    assert not isinstance(sixteen, Unsupported)
    assert sixteen.fields[0].utf8_capacity == 16


def test_subbyte_status_fields_keep_their_bit_width() -> None:
    contact = normalise_identifier("org.bluetooth.characteristic.contact_status_8")
    button = normalise_identifier("org.bluetooth.characteristic.pushbutton_status_8")

    assert not isinstance(contact, Unsupported)
    assert len(contact.fields) == 8
    assert {field.wire_type for field in contact.fields} == {WireType.UINT1}
    assert contact.fields[0].minimum == 0
    assert contact.fields[0].maximum == 1
    assert not isinstance(button, Unsupported)
    assert len(button.fields) == 4
    assert {field.wire_type for field in button.fields} == {WireType.UINT2}
    assert button.fields[0].maximum == 3


def test_object_name_capacity_is_the_stated_maximum() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.object_name")

    assert not isinstance(result, Unsupported)
    assert result.fields[0].utf8_capacity == 120


def test_one_off_string_size_and_named_gaps_stay_unsupported() -> None:
    preferred = normalise_identifier("org.bluetooth.characteristic.preferred_units")
    cooking = normalise_identifier("org.bluetooth.characteristic.cooking_conditions")
    zone = normalise_identifier("org.bluetooth.characteristic.cooking_zone_perceived_power")

    assert not isinstance(preferred, Unsupported)
    assert preferred.fields[0].wire_type is WireType.UINT16
    bounds = preferred.fields[0].array
    assert bounds is not None and (bounds.minimum, bounds.capacity) == (1, 256)
    assert isinstance(cooking, Unsupported)
    assert cooking.rule == "characteristic_uuid"
    assert isinstance(zone, Unsupported)
    assert zone.rule == "characteristic_uuid"


def test_special_cases_stay_unsupported_and_match_the_list() -> None:
    recorded = json.loads(SPECIAL_CASES.read_text(encoding="utf-8"))

    assert {item["identifier"]: item["rule"] for item in recorded} == _SPECIAL_CASE_RULES
    assert list(special_cases(ROOT)) == recorded
    for identifier, rule in {**_SPECIAL_CASE_RULES, **_SHARED_UNSUPPORTED}.items():
        result = normalise_identifier(identifier)
        assert isinstance(result, Unsupported)
        assert result.rule == rule


def test_passing_integer_endpoints_fit_the_wire() -> None:
    outside = (
        "org.bluetooth.characteristic.chromaticity_coordinate",
        "org.bluetooth.characteristic.volume_flow",
    )
    for identifier in outside:
        result = normalise_identifier(identifier)
        assert isinstance(result, Unsupported)
        assert result.rule == "range"

    for path in iter_characteristic_paths(ROOT):
        result = normalise_path(path, root=ROOT)
        if isinstance(result, Unsupported):
            continue
        for field in result.fields:
            span = integer_domain(field.wire_type)
            if span is None:
                continue
            low, high = span
            assert low <= field.minimum <= field.maximum <= high


def test_regeneration_is_deterministic(tmp_path: Path) -> None:
    first_ir = generate_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path / "first")
    second_ir = generate_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path / "second")
    first_cpp = emit_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path / "first")
    second_cpp = emit_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path / "second")

    assert first_ir == second_ir
    assert first_cpp == second_cpp


def test_generation_starts_from_clean_output_directories(tmp_path: Path) -> None:
    stale_ir = tmp_path / "generated/ir/1/org.bluetooth.characteristic.temperature_type.json"
    stale_code = tmp_path / "btsig/generated/temperature_type/src/temperature_type.c"
    kept = tmp_path / "btsig/generated/.clang-tidy"
    advertising = tmp_path / "btsig/generated/ad/.generated"
    assigned_numbers = tmp_path / "btsig/generated/assigned_numbers/.generated"
    for path in (stale_ir, stale_code, kept, advertising, assigned_numbers):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("stale", encoding="utf-8")

    generate_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    emit_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)

    assert not stale_ir.exists()
    assert not stale_code.parent.parent.exists()
    assert kept.read_text(encoding="utf-8") == "stale"
    assert advertising.read_text(encoding="utf-8") == "stale"
    assert assigned_numbers.read_text(encoding="utf-8") == "stale"


def test_emitted_code_calls_the_handwritten_codec(tmp_path: Path) -> None:
    generated = generate_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    emitted = emit_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    ir_paths = [path for path in generated if path.startswith("generated/ir/1/org.bluetooth.characteristic.")]
    c_paths = [
        path
        for path in emitted
        if path.endswith(".c") and not path.endswith("/enumerations.c") and "characteristic_uuids" not in path
    ]
    assert len(ir_paths) >= 30
    assert len(c_paths) == len(ir_paths)
    registry = emitted["btsig/generated/characteristic_uuids/src/characteristic_uuids.c"].decode()
    assert "0x2A6E" in registry
    assert "btsig_characteristic_descriptor_temperature" in registry
    assert all(len(line) <= 120 for line in registry.splitlines())
    assert "btsig/generated/enumerations/include/btsig/enumerations.h" in emitted
    assert not any(path.endswith((".cpp", ".hpp")) for path in emitted)
    for path in c_paths:
        text = emitted[path].decode()
        assert "btsig_codec_decode(" in text
        assert "btsig_codec_encode(" in text
        if "encode_sentinel_" in text:
            assert "btsig_codec_encode_sentinel(" in text
        assert "virtual " not in text
        assert all(len(line) <= 120 for line in text.splitlines())

    source = emitted["btsig/generated/temperature/src/temperature.c"].decode()
    header = emitted["btsig/generated/temperature/include/btsig/temperature.h"].decode()
    range_header = emitted["btsig/generated/temperature_range/include/btsig/temperature_range.h"].decode()
    high_voltage_header = emitted["btsig/generated/high_voltage/include/btsig/high_voltage.h"].decode()

    assert "btsig_codec_decode(" in source
    assert "btsig_codec_encode(" in source
    assert "btsig_codec_encode_sentinel(" in source
    assert "Temperature::decode" not in source
    assert "catalog" not in source
    assert "virtual " not in source
    assert "pow(" not in source
    assert "0.01" not in source
    assert "-32768" in source
    assert "BTSIG_CONCERN_DATA_RANGE(-27315, " in source
    assert ", 32767)" in source
    assert "_Static_assert" in source
    assert "btsig_decode_temperature" in header
    assert "btsig_characteristic_descriptor_temperature" in header
    assert "btsig_encode_temperature" in header
    assert "btsig_encode_sentinel_temperature" in header
    assert "@file temperature.h" in header
    assert "The Temperature characteristic is used to represent a temperature." in header
    assert "Unit is degrees Celsius with a resolution of 0.01 degrees Celsius." in header
    assert "@brief Decode temperature characteristic data." in header
    assert "@brief Encode temperature characteristic data." in header
    assert "@param[in] input Characteristic data to decode." in header
    assert "@param[in] context Reserved; may be NULL." in header
    assert "@param[out] value Decoded value. A single-field sentinel leaves this unchanged." in header
    assert "Compound decode stores each field schema value, including a declared special." in header
    assert "@param[in] value Value to encode." in header
    assert "const btsig_temperature* value, uint8_t* out, size_t out_size, size_t* written" in header
    assert "btsig_status status, uint8_t* out, size_t out_size, size_t* written" in header
    assert "@param[in] status Sentinel status declared by the schema." in header
    assert "@param[out] out Buffer receiving characteristic data." in header
    assert "@param[in] out_size Buffer capacity in bytes." in header
    assert "@param[out] written Number of bytes written on success." in header
    assert "@warning Discard the output on failure; it may be incomplete." in header
    assert "@return @ref btsig_error with status @ref BTSIG_OK on success." in header
    api_comments = header[header.index(" * @brief Decode ") :]
    assert "wire" not in api_comments
    assert "octets" not in api_comments
    assert "@par Status codes" not in api_comments
    assert "@pre" not in api_comments
    assert "@note" not in api_comments
    assert "must not be NULL" not in api_comments
    assert (
        "@brief The Temperature characteristic is used to represent a temperature.\n"
        " *\n"
        " * The structure of this characteristic is defined below."
    ) in header
    assert "typedef struct btsig_temperature " in header
    assert "double temperature" in header
    assert "Refer to Temperature characteristic in \\\\autoref" in range_header
    assert "@file high_voltage.h" in high_voltage_header
    assert (
        "The High Voltage characteristic is used to represent a measure of positive electric potential difference."
        in high_voltage_header
    )
    assert "Unit is volt with a resolution of 1/64V." in high_voltage_header
    assert "btsig_decode_temperature_range" in range_header
    assert "double minimum" in range_header
    assert "double maximum" in range_header
    last_name = emitted["btsig/generated/last_name/include/btsig/last_name.h"].decode()
    fixed_string = emitted["btsig/generated/fixed_string_16/include/btsig/fixed_string_16.h"].decode()
    object_name = emitted["btsig/generated/object_name/include/btsig/object_name.h"].decode()
    assert "uint16_t size;" in last_name
    assert "uint8_t data[512];" in last_name
    assert "last_name_length" not in last_name
    assert "uint16_t size;" in fixed_string
    assert "uint8_t data[16];" in fixed_string
    assert "uint8_t data[120];" in object_name
    body_sensor = emitted["btsig/generated/body_sensor_location/include/btsig/body_sensor_location.h"].decode()
    body_sensor_source = emitted["btsig/generated/body_sensor_location/src/body_sensor_location.c"].decode()
    assert "enum btsig_body_sensor_location_value {" in body_sensor
    assert "typedef uint" not in body_sensor
    assert "typedef enum" not in body_sensor
    assert "BTSIG_BODY_SENSOR_LOCATION_VALUE_CHEST = 1" in body_sensor
    assert "int32_t body_sensor_location" in body_sensor
    assert "sizeof(int32_t) == 4" in body_sensor_source
    glucose = emitted["btsig/generated/glucose_feature/include/btsig/glucose_feature.h"].decode()
    assert "enum btsig_glucose_feature_value {" in glucose
    assert "BTSIG_GLUCOSE_FEATURE_VALUE_LOW_BATTERY_DETECTION_DURING_MEASUREMENT = 1U << 0" in glucose
    assert "operator|" not in glucose
    assert "1U << 0" in glucose
    assert "1U << 11" not in glucose
    assert source.startswith("// Generated by `python -m tools.gss_ir.emit_cpp ")
    assert "Do not edit." in source


def test_emitted_ad_code_stays_in_its_own_output_tree(tmp_path: Path) -> None:
    generate_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    emitted = emit_advertising(root=ROOT, output_root=tmp_path)

    codec_sources = [
        path
        for path in emitted
        if path.startswith("btsig/generated/ad/")
        and path.endswith(".c")
        and path != "btsig/generated/ad/src/ad_types.c"
    ]
    assert len(codec_sources) == 40
    assert "btsig/generated/ad/include/btsig/ad/ad_types.h" in emitted
    assert all(path.startswith("btsig/generated/ad/") for path in emitted)
    registry = emitted["btsig/generated/ad/src/ad_types.c"].decode()
    assert "case BTSIG_AD_TYPE_TX_POWER_LEVEL" in registry
    assert "BTSIG_AD_TYPE_TX_POWER_LEVEL = 0x0A" in emitted["btsig/generated/ad/include/btsig/ad/ad_types.h"].decode()
    assert "btsig_ad_descriptor_tx_power_level()" in registry
    assert "#lizard forgives" in registry
    source = emitted["btsig/generated/ad/tx_power_level/src/tx_power_level.c"].decode()
    assert "btsig_ad_decode_tx_power_level" in source
    assert ".ad_type = 0x000A" in source


def test_characteristic_and_ad_emission_are_independently_owned(tmp_path: Path) -> None:
    generate_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    ad = emit_advertising(root=ROOT, output_root=tmp_path)
    emit_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)

    ad_source = tmp_path / "btsig/generated/ad/tx_power_level/src/tx_power_level.c"
    assert ad_source.read_bytes() == ad["btsig/generated/ad/tx_power_level/src/tx_power_level.c"]

    for path in (tmp_path / "generated/ir/1").glob("org.bluetooth.ad_type.*.json"):
        path.unlink()
    emit_advertising(root=ROOT, output_root=tmp_path)
    assert not (tmp_path / "btsig/generated/ad").exists()


def test_emitted_descriptions_escape_doxygen_commands(tmp_path: Path) -> None:
    document = normalise_identifier("org.bluetooth.characteristic.temperature")
    assert not isinstance(document, Unsupported)
    payload = json.loads(encode_ir(document))
    payload["description"] = "Summary @literal.\nDetails include \\autoref{section} and */."
    payload["fields"][0]["description"] = "Field @note with \\reference and */."
    ir_path = tmp_path / "generated/ir/1/org.bluetooth.characteristic.temperature.json"
    ir_path.parent.mkdir(parents=True)
    ir_path.write_bytes(encode_ir(decode_ir(json.dumps(payload).encode("utf-8"))))

    emitted = emit_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    header = emitted["btsig/generated/temperature/include/btsig/temperature.h"].decode()

    assert "@brief Summary \\@literal.\n *\n" in header
    assert r"Details include \\autoref{section} and *&#47;." in header
    assert r"@brief Field \@note with \\reference and *&#47;." in header
