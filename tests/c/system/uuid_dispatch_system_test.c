#include "btsig/battery_level.h"
#include "btsig/battery_level_status.h"
#include "btsig/characteristic_uuids/characteristic_uuids.h"
#include "btsig/co2_concentration.h"
#include "btsig/codec/codec.h"
#include "btsig/humidity.h"
#include "btsig/pressure.h"
#include "btsig/temperature.h"
#include "btsig/types/uuid.h"
#include "btsig/voc_concentration.h"

#include "test_support.h"

enum {
    temperature_uuid = 0x2A6E,
    humidity_uuid = 0x2A6F,
    pressure_uuid = 0x2A6D,
    battery_level_uuid = 0x2A19,
    battery_level_status_uuid = 0x2BED,
    battery_time_status_uuid = 0x2BEE,
    co2_concentration_uuid = 0x2B8C,
    voc_concentration_uuid = 0x2BE7,
};

static const double scaled_epsilon = 1e-9;
static const double sample_temperature = 23.45;
static const double sample_humidity = 62.34;
static const double sample_pressure = 25000.5;
static const uint8_t sample_battery_level = 42;
static const uint16_t sample_co2 = 412;
static const uint16_t sample_voc = 180;

static btsig_uuid uuid16(uint16_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = value}};
    return uuid;
}

static btsig_uuid uuid32(uint32_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_32, .as = {.u32 = value}};
    return uuid;
}

static void test_lookup_decodes_the_thingy_sig_characteristics(void** state) {
    const btsig_uuid temperature = uuid16(temperature_uuid);
    const btsig_uuid humidity = uuid16(humidity_uuid);
    const btsig_uuid pressure = uuid16(pressure_uuid);
    const btsig_uuid battery_level = uuid16(battery_level_uuid);
    const btsig_uuid battery_level_status = uuid16(battery_level_status_uuid);
    const btsig_uuid co2 = uuid16(co2_concentration_uuid);
    const btsig_uuid voc = uuid16(voc_concentration_uuid);
    const uint8_t temperature_wire[] = {0x29, 0x09};
    const uint8_t humidity_wire[] = {0x5A, 0x18};
    const uint8_t pressure_wire[] = {0x95, 0xD0, 0x03, 0x00};
    const uint8_t battery_wire[] = {0x2A};
    const uint8_t battery_level_status_wire[] = {0x00, 0x15, 0x00};
    const uint8_t co2_wire[] = {0x9C, 0x01};
    const uint8_t voc_wire[] = {0xB4, 0x00};
    const btsig_characteristic_descriptor* descriptor = NULL;
    btsig_temperature temperature_value = {0};
    btsig_humidity humidity_value = {0};
    btsig_pressure pressure_value = {0};
    btsig_battery_level battery_value = {0};
    btsig_battery_level_status battery_level_status_value = {0};
    btsig_co2_concentration co2_value = {0};
    btsig_voc_concentration voc_value = {0};
    btsig_uuid temperature_128 = {.kind = BTSIG_UUID_KIND_128};
    const btsig_uuid temperature_32 = uuid32(temperature_uuid);
    (void)state;

    btsig_uuid_expand(&temperature, temperature_128.as.u128);
    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&temperature, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, temperature_uuid);
    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&temperature_32, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, temperature_uuid);
    btsig_test_assert_error(btsig_codec_decode(descriptor, (btsig_bytes){temperature_wire, sizeof temperature_wire},
                                               NULL, &temperature_value, sizeof temperature_value),
                            BTSIG_OK);
    assert_float_equal(temperature_value.temperature, sample_temperature, scaled_epsilon);

    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&temperature_128, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, temperature_uuid);

    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&humidity, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, humidity_uuid);
    btsig_test_assert_error(btsig_codec_decode(descriptor, (btsig_bytes){humidity_wire, sizeof humidity_wire}, NULL,
                                               &humidity_value, sizeof humidity_value),
                            BTSIG_OK);
    assert_float_equal(humidity_value.humidity, sample_humidity, scaled_epsilon);

    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&pressure, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, pressure_uuid);
    btsig_test_assert_error(btsig_codec_decode(descriptor, (btsig_bytes){pressure_wire, sizeof pressure_wire}, NULL,
                                               &pressure_value, sizeof pressure_value),
                            BTSIG_OK);
    assert_float_equal(pressure_value.pressure, sample_pressure, scaled_epsilon);

    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&battery_level, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, battery_level_uuid);
    btsig_test_assert_error(btsig_codec_decode(descriptor, (btsig_bytes){battery_wire, sizeof battery_wire}, NULL,
                                               &battery_value, sizeof battery_value),
                            BTSIG_OK);
    assert_int_equal(battery_value.battery_level, sample_battery_level);

    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&battery_level_status, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, battery_level_status_uuid);
    btsig_test_assert_error(
        btsig_codec_decode(descriptor, (btsig_bytes){battery_level_status_wire, sizeof battery_level_status_wire}, NULL,
                           &battery_level_status_value, sizeof battery_level_status_value),
        BTSIG_OK);
    assert_int_equal(battery_level_status_value.flags, 0);
    assert_int_equal(battery_level_status_value.power_state, BTSIG_POWER_STATE_BATTERY_PRESENT);

    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&co2, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, co2_concentration_uuid);
    btsig_test_assert_error(
        btsig_codec_decode(descriptor, (btsig_bytes){co2_wire, sizeof co2_wire}, NULL, &co2_value, sizeof co2_value),
        BTSIG_OK);
    assert_int_equal(co2_value.co2_concentration, sample_co2);

    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&voc, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, voc_concentration_uuid);
    btsig_test_assert_error(
        btsig_codec_decode(descriptor, (btsig_bytes){voc_wire, sizeof voc_wire}, NULL, &voc_value, sizeof voc_value),
        BTSIG_OK);
    assert_int_equal(voc_value.voc_concentration, sample_voc);
}

static void test_lookup_rejects_unknown_and_invalid_uuids(void** state) {
    const btsig_uuid unknown = uuid16(battery_time_status_uuid);
    const btsig_uuid temperature = uuid16(temperature_uuid);
    const btsig_uuid wide32 = uuid32(0x00010000U);
    const btsig_characteristic_descriptor* kept = btsig_characteristic_descriptor_temperature();
    const btsig_characteristic_descriptor* descriptor = kept;
    btsig_uuid vendor = {.kind = BTSIG_UUID_KIND_128};
    (void)state;

    vendor.as.u128[0] = 0x01;
    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&unknown, &descriptor), BTSIG_UNKNOWN_UUID);
    assert_ptr_equal(descriptor, kept);
    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&wide32, &descriptor), BTSIG_UNKNOWN_UUID);
    assert_ptr_equal(descriptor, kept);
    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&vendor, &descriptor), BTSIG_UNKNOWN_UUID);
    assert_ptr_equal(descriptor, kept);
    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(NULL, &descriptor), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_characteristic_descriptor_by_uuid(&temperature, NULL), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_lookup_decodes_the_thingy_sig_characteristics),
        cmocka_unit_test(test_lookup_rejects_unknown_and_invalid_uuids),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
