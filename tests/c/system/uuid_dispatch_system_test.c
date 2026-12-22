#include "btsig/battery_level.h"
#include "btsig/characteristic_dispatch/characteristic_dispatch.h"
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
    co2_concentration_uuid = 0x2B8C,
    voc_concentration_uuid = 0x2BE7,
};

static btsig_uuid uuid16(uint16_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = value}};
    return uuid;
}

static const btsig_characteristic_descriptor* descriptor_for(uint16_t assigned) {
    const btsig_uuid uuid = uuid16(assigned);
    const btsig_characteristic_descriptor* descriptor = NULL;
    btsig_test_assert_error(btsig_characteristic_descriptor_for_uuid(&uuid, &descriptor), BTSIG_OK);
    assert_non_null(descriptor);
    assert_int_equal(descriptor->identity.uuid, assigned);
    return descriptor;
}

static void assert_named_decode_matches(uint16_t assigned, btsig_bytes input, void* named, void* looked,
                                        size_t value_size, btsig_status status) {
    const btsig_characteristic_descriptor* descriptor = descriptor_for(assigned);
    assert_int_equal(descriptor->layout.size, value_size);
    btsig_test_assert_error(btsig_codec_decode(descriptor, input, NULL, looked, value_size), status);
    assert_memory_equal(named, looked, value_size);
}

static void test_lookup_decodes_thingy_sig_characteristics(void** state) {
    const uint8_t temperature_wire[] = {0x29, 0x09};
    const uint8_t humidity_wire[] = {0x5A, 0x18};
    const uint8_t pressure_wire[] = {0x95, 0xD0, 0x03, 0x00};
    const uint8_t battery_wire[] = {0x2A};
    const uint8_t co2_wire[] = {0x9C, 0x01};
    const uint8_t voc_wire[] = {0xB4, 0x00};
    btsig_temperature temperature = {0};
    btsig_temperature temperature_lookup = {0};
    btsig_humidity humidity = {0};
    btsig_humidity humidity_lookup = {0};
    btsig_pressure pressure = {0};
    btsig_pressure pressure_lookup = {0};
    btsig_battery_level battery = {0};
    btsig_battery_level battery_lookup = {0};
    btsig_co2_concentration co2 = {0};
    btsig_co2_concentration co2_lookup = {0};
    btsig_voc_concentration voc = {0};
    btsig_voc_concentration voc_lookup = {0};
    (void)state;

    btsig_test_assert_error(
        btsig_decode_temperature((btsig_bytes){temperature_wire, sizeof temperature_wire}, NULL, &temperature),
        BTSIG_OK);
    assert_named_decode_matches(temperature_uuid, (btsig_bytes){temperature_wire, sizeof temperature_wire},
                                &temperature, &temperature_lookup, sizeof temperature, BTSIG_OK);

    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){humidity_wire, sizeof humidity_wire}, NULL, &humidity),
                            BTSIG_OK);
    assert_named_decode_matches(humidity_uuid, (btsig_bytes){humidity_wire, sizeof humidity_wire}, &humidity,
                                &humidity_lookup, sizeof humidity, BTSIG_OK);

    btsig_test_assert_error(btsig_decode_pressure((btsig_bytes){pressure_wire, sizeof pressure_wire}, NULL, &pressure),
                            BTSIG_OK);
    assert_named_decode_matches(pressure_uuid, (btsig_bytes){pressure_wire, sizeof pressure_wire}, &pressure,
                                &pressure_lookup, sizeof pressure, BTSIG_OK);

    btsig_test_assert_error(
        btsig_decode_battery_level((btsig_bytes){battery_wire, sizeof battery_wire}, NULL, &battery), BTSIG_OK);
    assert_named_decode_matches(battery_level_uuid, (btsig_bytes){battery_wire, sizeof battery_wire}, &battery,
                                &battery_lookup, sizeof battery, BTSIG_OK);

    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){co2_wire, sizeof co2_wire}, NULL, &co2),
                            BTSIG_OK);
    assert_named_decode_matches(co2_concentration_uuid, (btsig_bytes){co2_wire, sizeof co2_wire}, &co2, &co2_lookup,
                                sizeof co2, BTSIG_OK);

    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){voc_wire, sizeof voc_wire}, NULL, &voc),
                            BTSIG_OK);
    assert_named_decode_matches(voc_concentration_uuid, (btsig_bytes){voc_wire, sizeof voc_wire}, &voc, &voc_lookup,
                                sizeof voc, BTSIG_OK);
}

static void test_lookup_accepts_sig_base_128_bit_expansion(void** state) {
    const btsig_uuid temperature = uuid16(temperature_uuid);
    btsig_uuid expanded = {.kind = BTSIG_UUID_KIND_128};
    const btsig_characteristic_descriptor* descriptor = NULL;
    (void)state;

    btsig_uuid_expand(&temperature, expanded.as.u128);
    btsig_test_assert_error(btsig_characteristic_descriptor_for_uuid(&expanded, &descriptor), BTSIG_OK);
    assert_non_null(descriptor);
    assert_int_equal(descriptor->identity.uuid, temperature_uuid);
}

static void test_lookup_rejects_unknown_and_non_sig_uuids(void** state) {
    const btsig_uuid unknown = uuid16(0xFFFF);
    const btsig_uuid temperature = uuid16(temperature_uuid);
    btsig_uuid vendor = {.kind = BTSIG_UUID_KIND_128};
    const btsig_characteristic_descriptor* descriptor = NULL;
    (void)state;

    btsig_uuid_expand(&temperature, vendor.as.u128);
    vendor.as.u128[0] ^= 0x01;
    descriptor = descriptor_for(temperature_uuid);
    btsig_test_assert_error(btsig_characteristic_descriptor_for_uuid(&unknown, &descriptor), BTSIG_UNKNOWN_UUID);
    assert_null(descriptor);
    descriptor = descriptor_for(temperature_uuid);
    btsig_test_assert_error(btsig_characteristic_descriptor_for_uuid(&vendor, &descriptor), BTSIG_UNKNOWN_UUID);
    assert_null(descriptor);
}

static void test_lookup_rejects_invalid_arguments(void** state) {
    const btsig_uuid temperature = uuid16(temperature_uuid);
    const btsig_characteristic_descriptor* descriptor = descriptor_for(temperature_uuid);
    (void)state;

    btsig_test_assert_error(btsig_characteristic_descriptor_for_uuid(NULL, &descriptor), BTSIG_INVALID_ARGUMENT);
    assert_null(descriptor);
    btsig_test_assert_error(btsig_characteristic_descriptor_for_uuid(&temperature, NULL), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_lookup_decodes_thingy_sig_characteristics),
        cmocka_unit_test(test_lookup_accepts_sig_base_128_bit_expansion),
        cmocka_unit_test(test_lookup_rejects_unknown_and_non_sig_uuids),
        cmocka_unit_test(test_lookup_rejects_invalid_arguments),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
