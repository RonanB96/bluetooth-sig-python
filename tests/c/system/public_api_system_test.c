#include "btsig/battery_level.h"
#include "btsig/imd_status.h"
#include "btsig/media_player_name.h"
#include "btsig/object_type.h"
#include "btsig/power.h"
#include "btsig/report_map.h"
#include "btsig/rsc_measurement.h"
#include "btsig/types/uuid.h"

#include <string.h>

#include "test_support.h"

size_t btsig_system_public_type_size(void);

static void test_public_headers_compile_with_public_status(void** state) {
    btsig_status public_status = BTSIG_OK;
    const btsig_error unknown_uuid = btsig_error_from_status(BTSIG_UNKNOWN_UUID);
    (void)state;
    assert_true(btsig_system_public_type_size() > 0);
    assert_int_equal(public_status, BTSIG_OK);
    assert_int_equal(unknown_uuid.status, BTSIG_UNKNOWN_UUID);
}

static void test_known_characteristic_round_trip(void** state) {
    const uint8_t wire[] = {73};
    btsig_battery_level value = {0};
    uint8_t output[1] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.battery_level, 73);
    btsig_test_assert_error(btsig_encode_battery_level(&value, output, sizeof output, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(output, wire, sizeof wire);
}

static void test_generated_enum_avoids_public_status_tag(void** state) {
    const uint8_t wire[] = {0x01, 0x00, 0x34, 0x12, 0x01, 0x00, 0x00};
    btsig_imd_status value = {
        .status = BTSIG_IMD_STATUS_STATUS_USER_DEFINED_LOW_RED_LIMIT_OF_THE_PROCESS_TOLERANCE_VALUE_EXCEEDED,
    };
    uint8_t output[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_imd_status((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.status,
                     BTSIG_IMD_STATUS_STATUS_USER_DEFINED_LOW_RED_LIMIT_OF_THE_PROCESS_TOLERANCE_VALUE_EXCEEDED);
    assert_int_equal(value.status_reserved, 0);
    assert_int_equal(value.uuid, 0x1234);
    btsig_test_assert_error(btsig_encode_imd_status(&value, output, sizeof output, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(output, wire, sizeof wire);
}

static void test_optional_scaled_variable_and_uuid_workflows(void** state) {
    const uint8_t measurement_wire[] = {0x03, 0x00, 0x01, 0x50, 0x64, 0x00, 0x0A, 0x00, 0x00, 0x00};
    const uint8_t uuid_wire[] = {0x0D, 0x18};
    const uint8_t text_wire[] = {0xC3, 0xA9, 'x', 0};
    btsig_rsc_measurement measurement = {
        .flags = BTSIG_RSC_MEASUREMENT_FLAGS_INSTANTANEOUS_STRIDE_LENGTH_PRESENT,
    };
    btsig_object_type object = {0};
    btsig_media_player_name name = {0};
    btsig_report_map map = {0};
    uint8_t output[sizeof measurement_wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(
        btsig_decode_rsc_measurement((btsig_bytes){measurement_wire, sizeof measurement_wire}, NULL, &measurement),
        BTSIG_OK);
    assert_float_equal(measurement.instantaneous_speed, 1.0, 1e-12);
    assert_float_equal(measurement.instantaneous_stride_length, 1.0, 1e-12);
    assert_float_equal(measurement.total_distance, 1.0, 1e-12);
    btsig_test_assert_error(btsig_encode_rsc_measurement(&measurement, output, sizeof output, &written), BTSIG_OK);
    assert_memory_equal(output, measurement_wire, sizeof measurement_wire);

    btsig_test_assert_error(btsig_decode_object_type((btsig_bytes){uuid_wire, sizeof uuid_wire}, NULL, &object),
                            BTSIG_OK);
    assert_int_equal(object.object_type.kind, BTSIG_UUID_KIND_16);
    assert_int_equal(object.object_type.as.u16, 0x180D);
    btsig_test_assert_error(btsig_decode_media_player_name((btsig_bytes){text_wire, sizeof text_wire}, NULL, &name),
                            BTSIG_OK);
    assert_memory_equal(name.media_player_name.data, text_wire, sizeof text_wire);
    btsig_test_assert_error(btsig_decode_report_map((btsig_bytes){text_wire, sizeof text_wire}, NULL, &map), BTSIG_OK);
    assert_int_equal(map.report_map.count, sizeof text_wire);
    assert_memory_equal(map.report_map.data, text_wire, sizeof text_wire);
}

static void test_public_uuid32_kind(void** state) {
    // 12345678-0000-1000-8000-00805F9B34FB, least significant octet first.
    const uint8_t expanded[BTSIG_UUID128_OCTETS] = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                                    0x00, 0x10, 0x00, 0x00, 0x78, 0x56, 0x34, 0x12};
    const uint8_t wire[BTSIG_UUID32_OCTETS] = {0x78, 0x56, 0x34, 0x12};
    btsig_uuid uuid32 = {.kind = BTSIG_UUID_KIND_32};
    const btsig_uuid low16 = {.kind = BTSIG_UUID_KIND_16, .as.u16 = 0x5678};
    btsig_uuid alias128 = {.kind = BTSIG_UUID_KIND_128};
    btsig_uuid128 out = {0};
    uint8_t written[BTSIG_UUID32_OCTETS] = {0};
    (void)state;

    uuid32.as.u32 = btsig_uuid32_read(wire);
    assert_int_equal(uuid32.kind, BTSIG_UUID_KIND_32);
    assert_int_equal(uuid32.as.u32, 0x12345678);
    btsig_uuid32_write(uuid32.as.u32, written);
    assert_memory_equal(written, wire, sizeof wire);
    btsig_uuid_expand(&uuid32, out);
    assert_memory_equal(out, expanded, sizeof expanded);
    memcpy(alias128.as.u128, expanded, sizeof expanded);
    assert_true(btsig_uuid_equal(&uuid32, &alias128));
    assert_false(btsig_uuid128_on_base(expanded));
    assert_false(btsig_uuid_equal(&uuid32, &low16));
}

static void test_all_failure_categories_preserve_outputs(void** state) {
    const uint8_t two_bytes[] = {1, 2};
    const uint8_t unknown_power[] = {0xFF, 0xFF, 0xFF};
    const uint8_t invalid_power[] = {0xFE, 0xFF, 0xFF};
    btsig_battery_level battery = {.battery_level = 7};
    btsig_battery_level preserved = {.battery_level = 7};
    btsig_power power = {0};
    uint8_t output[] = {0xAA};
    size_t written = 19;
    (void)state;

    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){NULL, 0}, NULL, &battery),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(battery.battery_level, preserved.battery_level);
    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){two_bytes, sizeof two_bytes}, NULL, &battery),
                            BTSIG_LENGTH_MISMATCH);
    assert_int_equal(battery.battery_level, preserved.battery_level);

    battery.battery_level = 101;
    btsig_test_assert_error(btsig_encode_battery_level(&battery, output, sizeof output, &written), BTSIG_OUT_OF_RANGE);
    assert_int_equal(written, 19);
    assert_int_equal(output[0], 0xAA);
    battery.battery_level = 100;
    btsig_test_assert_error(btsig_encode_battery_level(&battery, NULL, 0, &written), BTSIG_BUFFER_TOO_SMALL);
    btsig_test_assert_error(btsig_encode_battery_level(NULL, output, sizeof output, &written), BTSIG_INVALID_ARGUMENT);

    btsig_test_assert_error(btsig_decode_power((btsig_bytes){unknown_power, sizeof unknown_power}, NULL, &power),
                            BTSIG_NOT_KNOWN);
    btsig_test_assert_error(btsig_decode_power((btsig_bytes){invalid_power, sizeof invalid_power}, NULL, &power),
                            BTSIG_NOT_VALID);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_public_headers_compile_with_public_status),
        cmocka_unit_test(test_known_characteristic_round_trip),
        cmocka_unit_test(test_generated_enum_avoids_public_status_tag),
        cmocka_unit_test(test_optional_scaled_variable_and_uuid_workflows),
        cmocka_unit_test(test_public_uuid32_kind),
        cmocka_unit_test(test_all_failure_categories_preserve_outputs),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
