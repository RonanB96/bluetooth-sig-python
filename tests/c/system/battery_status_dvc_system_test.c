#include "btsig/battery_level_status.h"
#include "btsig/descriptor_value_changed.h"
#include "btsig/enumerations.h"
#include "btsig/types/uuid.h"

#include <string.h>

#include "test_support.h"

enum {
    battery_level_status_uuid = 0x2BED,
    descriptor_value_changed_uuid = 0x2A7D,
    temperature_uuid = 0x2A6E,
};

static void fill_unknown_power_state(btsig_battery_level_status* value) {
    value->power_state = BTSIG_POWER_STATE_BATTERY_PRESENT;
    value->wired_external_power_source_connected = BTSIG_WIRED_EXTERNAL_POWER_SOURCE_CONNECTED_UNKNOWN;
    value->wireless_external_power_source_connected = BTSIG_WIRED_EXTERNAL_POWER_SOURCE_CONNECTED_UNKNOWN;
    value->battery_charge_state = BTSIG_BATTERY_CHARGE_STATE_UNKNOWN;
    value->battery_charge_level = BTSIG_BATTERY_CHARGE_LEVEL_UNKNOWN;
    value->charging_type = BTSIG_CHARGING_TYPE_UNKNOWN_OR_NOT_CHARGING;
}

static void test_battery_level_status_optional_fields_follow_flags(void** state) {
    // Flags 0; Power State: Battery Present, Wired Unknown, Wireless Unknown.
    const uint8_t required[] = {0x00, 0x15, 0x00};
    const uint8_t with_identifier[] = {0x01, 0x15, 0x00, 0xA1, 0x00};
    const uint8_t with_level[] = {0x02, 0x15, 0x00, 0x57};
    const uint8_t with_additional[] = {0x04, 0x15, 0x00, 0x05};
    const uint8_t all_optional[] = {0x07, 0x15, 0x00, 0xA1, 0x00, 0x57, 0x05};
    btsig_battery_level_status value = {0};
    uint8_t encoded[sizeof all_optional] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_battery_level_status()->identity.uuid, battery_level_status_uuid);
    btsig_test_assert_error(btsig_decode_battery_level_status((btsig_bytes){required, sizeof required}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.flags, 0);
    assert_int_equal(value.power_state, BTSIG_POWER_STATE_BATTERY_PRESENT);
    assert_int_equal(value.wired_external_power_source_connected, BTSIG_WIRED_EXTERNAL_POWER_SOURCE_CONNECTED_UNKNOWN);
    assert_int_equal(value.wireless_external_power_source_connected,
                     BTSIG_WIRED_EXTERNAL_POWER_SOURCE_CONNECTED_UNKNOWN);
    assert_int_equal(value.identifier, 0);
    assert_int_equal(value.battery_level, 0);
    btsig_test_assert_error(btsig_encode_battery_level_status(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof required);
    assert_memory_equal(encoded, required, sizeof required);

    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){with_identifier, sizeof with_identifier}, NULL, &value),
        BTSIG_OK);
    assert_int_equal(value.flags, BTSIG_BATTERY_LEVEL_STATUS_FLAGS_IDENTIFIER_PRESENT);
    assert_int_equal(value.identifier, 0x00A1);
    assert_int_equal(value.battery_level, 0);
    written = 0;
    btsig_test_assert_error(btsig_encode_battery_level_status(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, with_identifier, sizeof with_identifier);

    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){with_level, sizeof with_level}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.battery_level, 87);
    written = 0;
    btsig_test_assert_error(btsig_encode_battery_level_status(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, with_level, sizeof with_level);

    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){with_additional, sizeof with_additional}, NULL, &value),
        BTSIG_OK);
    assert_int_equal(value.service_required, BTSIG_SERVICE_REQUIRED_TRUE_VALUE);
    assert_int_equal(value.additional_status, BTSIG_ADDITIONAL_STATUS_BATTERY_FAULT);
    written = 0;
    btsig_test_assert_error(btsig_encode_battery_level_status(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, with_additional, sizeof with_additional);

    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){all_optional, sizeof all_optional}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.identifier, 0x00A1);
    assert_int_equal(value.battery_level, 87);
    assert_int_equal(value.service_required, BTSIG_SERVICE_REQUIRED_TRUE_VALUE);
    written = 0;
    btsig_test_assert_error(btsig_encode_battery_level_status(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof all_optional);
    assert_memory_equal(encoded, all_optional, sizeof all_optional);
}

static void test_battery_level_status_rejects_truncated_optional_fields(void** state) {
    const uint8_t missing_identifier[] = {0x01, 0x15, 0x00};
    const uint8_t short_identifier[] = {0x01, 0x15, 0x00, 0xA1};
    const uint8_t missing_level[] = {0x02, 0x15, 0x00};
    const uint8_t missing_additional[] = {0x04, 0x15, 0x00};
    btsig_battery_level_status value = {0};
    (void)state;

    value.identifier = 9;
    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){missing_identifier, sizeof missing_identifier}, NULL, &value),
        BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value.identifier, 9);
    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){short_identifier, sizeof short_identifier}, NULL, &value),
        BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value.identifier, 9);

    value.battery_level = 7;
    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){missing_level, sizeof missing_level}, NULL, &value),
        BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value.battery_level, 7);

    value.service_required = BTSIG_SERVICE_REQUIRED_UNKNOWN;
    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){missing_additional, sizeof missing_additional}, NULL, &value),
        BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value.service_required, BTSIG_SERVICE_REQUIRED_UNKNOWN);
}

static void test_battery_level_status_level_zero_and_one_hundred(void** state) {
    const uint8_t empty[] = {0x02, 0x15, 0x00, 0x00};
    const uint8_t full[] = {0x02, 0x15, 0x00, 0x64};
    btsig_battery_level_status value = {0};
    uint8_t encoded[sizeof full] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_battery_level_status((btsig_bytes){empty, sizeof empty}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.battery_level, 0);
    btsig_test_assert_error(btsig_encode_battery_level_status(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof empty);
    assert_memory_equal(encoded, empty, sizeof empty);

    btsig_test_assert_error(btsig_decode_battery_level_status((btsig_bytes){full, sizeof full}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.battery_level, 100);
    written = 0;
    btsig_test_assert_error(btsig_encode_battery_level_status(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof full);
    assert_memory_equal(encoded, full, sizeof full);
}

static void test_battery_level_status_rejects_charging_type_rfu(void** state) {
    const uint8_t charging_type_five[] = {0x00, 0x15, 0x0A};
    const uint8_t charging_type_seven[] = {0x00, 0x15, 0x0E};
    btsig_battery_level_status value = {0};
    btsig_battery_level_status encoded_value = {0};
    uint8_t encoded[sizeof charging_type_five] = {0xAA, 0xAA, 0xAA};
    const uint8_t unchanged[sizeof charging_type_five] = {0xAA, 0xAA, 0xAA};
    size_t written = 19;
    (void)state;

    value.charging_type = BTSIG_CHARGING_TYPE_FLOAT_VALUE;
    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){charging_type_five, sizeof charging_type_five}, NULL, &value),
        BTSIG_OUT_OF_RANGE);
    assert_int_equal(value.charging_type, BTSIG_CHARGING_TYPE_FLOAT_VALUE);
    btsig_test_assert_error(
        btsig_decode_battery_level_status((btsig_bytes){charging_type_seven, sizeof charging_type_seven}, NULL, &value),
        BTSIG_OUT_OF_RANGE);
    assert_int_equal(value.charging_type, BTSIG_CHARGING_TYPE_FLOAT_VALUE);

    fill_unknown_power_state(&encoded_value);
    encoded_value.charging_type = (enum btsig_charging_type)5;
    btsig_test_assert_error(btsig_encode_battery_level_status(&encoded_value, encoded, sizeof encoded, &written),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(written, 19);
    assert_memory_equal(encoded, unchanged, sizeof encoded);
    encoded_value.charging_type = (enum btsig_charging_type)7;
    btsig_test_assert_error(btsig_encode_battery_level_status(&encoded_value, encoded, sizeof encoded, &written),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(written, 19);
    assert_memory_equal(encoded, unchanged, sizeof encoded);
}

static void test_battery_level_status_service_required_rfu(void** state) {
    const uint8_t wire[] = {0x04, 0x15, 0x00, 0x03};
    btsig_battery_level_status value = {0};
    uint8_t encoded[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_battery_level_status((btsig_bytes){wire, sizeof wire}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.service_required, BTSIG_SERVICE_REQUIRED_RFU);
    btsig_test_assert_error(btsig_encode_battery_level_status(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_battery_level_status_rejects_level_above_one_hundred(void** state) {
    const uint8_t wire[] = {0x02, 0x15, 0x00, 0x65};
    btsig_battery_level_status value = {0};
    btsig_battery_level_status encoded_value = {0};
    uint8_t encoded[sizeof wire] = {0xAA, 0xAA, 0xAA, 0xAA};
    const uint8_t unchanged[sizeof wire] = {0xAA, 0xAA, 0xAA, 0xAA};
    size_t written = 19;
    (void)state;

    value.battery_level = 7;
    btsig_test_assert_error(btsig_decode_battery_level_status((btsig_bytes){wire, sizeof wire}, NULL, &value),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(value.battery_level, 7);
    fill_unknown_power_state(&encoded_value);
    encoded_value.flags = BTSIG_BATTERY_LEVEL_STATUS_FLAGS_BATTERY_LEVEL_PRESENT;
    encoded_value.battery_level = 101;
    btsig_test_assert_error(btsig_encode_battery_level_status(&encoded_value, encoded, sizeof encoded, &written),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(written, 19);
    assert_memory_equal(encoded, unchanged, sizeof encoded);
}

static void test_descriptor_value_changed_uuid16_and_uuid128(void** state) {
    const uint8_t uuid16_wire[] = {0x08, 0x00, 0x6E, 0x2A};
    const uint8_t uuid128_wire[] = {0x11, 0x00, 0x10, 0x32, 0x54, 0x76, 0x98, 0xBA, 0xDC,
                                    0xFE, 0xEF, 0xCD, 0xAB, 0x89, 0x67, 0x45, 0x23, 0x01};
    const uint8_t reserved_rfu[] = {0x28, 0x00, 0x6E, 0x2A};
    const uint8_t short_uuid[] = {0x08, 0x00, 0x6E};
    btsig_descriptor_value_changed value = {0};
    uint8_t encoded[sizeof uuid128_wire] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_descriptor_value_changed()->identity.uuid,
                     descriptor_value_changed_uuid);
    btsig_test_assert_error(
        btsig_decode_descriptor_value_changed((btsig_bytes){uuid16_wire, sizeof uuid16_wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.flags, BTSIG_DESCRIPTOR_VALUE_CHANGED_FLAGS_CHANGE_TO_ES_MEASUREMENT_DESCRIPTOR);
    assert_int_equal(value.characteristic_uuid.kind, BTSIG_UUID_KIND_16);
    assert_int_equal(value.characteristic_uuid.as.u16, temperature_uuid);
    btsig_test_assert_error(btsig_encode_descriptor_value_changed(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof uuid16_wire);
    assert_memory_equal(encoded, uuid16_wire, sizeof uuid16_wire);

    btsig_test_assert_error(
        btsig_decode_descriptor_value_changed((btsig_bytes){uuid128_wire, sizeof uuid128_wire}, NULL, &value),
        BTSIG_OK);
    assert_int_equal(value.flags,
                     BTSIG_DESCRIPTOR_VALUE_CHANGED_FLAGS_SOURCE_OF_CHANGE |
                         BTSIG_DESCRIPTOR_VALUE_CHANGED_FLAGS_CHANGE_TO_CHARACTERISTIC_USER_DESCRIPTION_DESCRIPTOR);
    assert_int_equal(value.characteristic_uuid.kind, BTSIG_UUID_KIND_128);
    assert_memory_equal(value.characteristic_uuid.as.u128, uuid128_wire + 2, BTSIG_UUID128_OCTETS);
    written = 0;
    btsig_test_assert_error(btsig_encode_descriptor_value_changed(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof uuid128_wire);
    assert_memory_equal(encoded, uuid128_wire, sizeof uuid128_wire);

    // KC-002: a non-zero reserved span is retained; Table 3.16 still places bit 5
    // in that span.
    btsig_test_assert_error(
        btsig_decode_descriptor_value_changed((btsig_bytes){reserved_rfu, sizeof reserved_rfu}, NULL, &value),
        BTSIG_OK);
    assert_int_equal(value.flags_reserved, 1);
    written = 0;
    btsig_test_assert_error(btsig_encode_descriptor_value_changed(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, reserved_rfu, sizeof reserved_rfu);

    value.flags_reserved = 9;
    btsig_test_assert_error(
        btsig_decode_descriptor_value_changed((btsig_bytes){short_uuid, sizeof short_uuid}, NULL, &value),
        BTSIG_LENGTH_MISMATCH);
    assert_int_equal(value.flags_reserved, 9);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_battery_level_status_optional_fields_follow_flags),
        cmocka_unit_test(test_battery_level_status_rejects_truncated_optional_fields),
        cmocka_unit_test(test_battery_level_status_level_zero_and_one_hundred),
        cmocka_unit_test(test_battery_level_status_rejects_charging_type_rfu),
        cmocka_unit_test(test_battery_level_status_service_required_rfu),
        cmocka_unit_test(test_battery_level_status_rejects_level_above_one_hundred),
        cmocka_unit_test(test_descriptor_value_changed_uuid16_and_uuid128),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
