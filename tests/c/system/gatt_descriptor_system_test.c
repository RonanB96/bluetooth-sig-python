#include "btsig/descriptors/characteristic_user_description.h"
#include "btsig/descriptors/client_characteristic_configuration.h"
#include "btsig/descriptors/descriptors.h"
#include "btsig/descriptors/es_configuration.h"
#include "btsig/descriptors/es_measurement.h"
#include "btsig/descriptors/es_trigger_setting.h"
#include "btsig/descriptors/valid_range.h"
#include "btsig/humidity.h"
#include "btsig/pressure.h"
#include "btsig/temperature.h"
#include "btsig/types/uuid.h"

#include <string.h>

#include "test_support.h"

enum {
    user_description_uuid = 0x2901,
    client_configuration_uuid = 0x2902,
    valid_range_uuid = 0x2906,
    es_configuration_uuid = 0x290B,
    es_measurement_uuid = 0x290C,
    es_trigger_setting_uuid = 0x290D,
    unmapped_descriptor_uuid = 0x2900,
    time_interval_seconds = 60,
};

static btsig_uuid uuid16(uint16_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = value}};
    return uuid;
}

static btsig_uuid uuid32(uint32_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_32, .as = {.u32 = value}};
    return uuid;
}

static btsig_context attached_context(const btsig_characteristic_descriptor* attached) {
    const btsig_context context = {.attached = attached};
    return context;
}

static void test_client_characteristic_configuration_round_trip(void** state) {
    const uint8_t wire[] = {0x01, 0x00};
    const btsig_uuid uuid = uuid16(client_configuration_uuid);
    const btsig_schema_descriptor* descriptor = NULL;
    btsig_client_characteristic_configuration value = {0};
    uint8_t encoded[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_gatt_descriptor_by_uuid(&uuid, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, client_configuration_uuid);
    btsig_test_assert_error(
        btsig_decode_client_characteristic_configuration((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.characteristic_configuration_bits, BTSIG_CHARACTERISTIC_CONFIGURATION_BITS_NOTIFICATION);
    value.characteristic_configuration_bits = BTSIG_CHARACTERISTIC_CONFIGURATION_BITS_NOTIFICATION;
    btsig_test_assert_error(btsig_encode_client_characteristic_configuration(&value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_characteristic_user_description_round_trip(void** state) {
    const uint8_t wire[] = {0x4C, 0x61, 0x62};
    btsig_characteristic_user_description value = {0};
    uint8_t encoded[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(
        btsig_decode_characteristic_user_description((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.characteristic_user_description.size, sizeof wire);
    assert_memory_equal(value.characteristic_user_description.data, wire, sizeof wire);
    btsig_test_assert_error(btsig_encode_characteristic_user_description(&value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_es_configuration_round_trip(void** state) {
    const uint8_t wire[] = {0x01};
    btsig_es_configuration value = {0};
    uint8_t encoded[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_es_configuration((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.trigger_logic, BTSIG_TRIGGER_LOGIC_BOOLEAN_OR);
    btsig_test_assert_error(btsig_encode_es_configuration(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_es_measurement_round_trip_and_uncertainty_not_available(void** state) {
    const uint8_t wire[] = {0x00, 0x00, 0x01, 0x10, 0x0E, 0x00, 0x84, 0x03, 0x00, 0x01, 0x02};
    const uint8_t unavailable[] = {0x00, 0x00, 0x01, 0x10, 0x0E, 0x00, 0x84, 0x03, 0x00, 0x01, 0xFF};
    const btsig_uuid measurement_uuid = uuid16(es_measurement_uuid);
    btsig_es_measurement value = {0};
    uint8_t encoded[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_es_measurement((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.flags, 0);
    assert_int_equal(value.sampling_function, BTSIG_SAMPLING_FUNCTION_INSTANTANEOUS);
    assert_int_equal(value.measurement_period, 3600);
    assert_int_equal(value.update_interval, 900);
    assert_int_equal(value.application, BTSIG_APPLICATION_AIR);
    assert_true(value.measurement_uncertainty == 1.0);
    btsig_test_assert_error(btsig_encode_es_measurement(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);

    value.measurement_uncertainty = 7.5;
    btsig_test_assert_error(btsig_decode_es_measurement((btsig_bytes){unavailable, sizeof unavailable}, NULL, &value),
                            BTSIG_NOT_AVAILABLE);
    assert_int_equal(value.flags, 0);
    assert_int_equal(value.sampling_function, BTSIG_SAMPLING_FUNCTION_INSTANTANEOUS);
    assert_int_equal(value.measurement_period, 3600);
    assert_int_equal(value.update_interval, 900);
    assert_int_equal(value.application, BTSIG_APPLICATION_AIR);
    memset(encoded, 0, sizeof encoded);
    written = 0;
    btsig_test_assert_error(btsig_encode_gatt_descriptor_sentinel(&measurement_uuid, BTSIG_NOT_AVAILABLE, &value,
                                                                  sizeof value, NULL, encoded, sizeof encoded,
                                                                  &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof unavailable);
    assert_memory_equal(encoded, unavailable, sizeof unavailable);
}

static void test_es_measurement_rejects_rfu_flags(void** state) {
    const uint8_t rfu[] = {0x01, 0x00, 0x01, 0x10, 0x0E, 0x00, 0x84, 0x03, 0x00, 0x01, 0x02};
    const uint8_t zero_flags[] = {0x00, 0x00, 0x01, 0x10, 0x0E, 0x00, 0x84, 0x03, 0x00, 0x01, 0x02};
    btsig_es_measurement value = {.flags = 7};
    uint8_t encoded[sizeof zero_flags] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_es_measurement((btsig_bytes){rfu, sizeof rfu}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.flags, 1);
    btsig_test_assert_error(btsig_decode_es_measurement((btsig_bytes){zero_flags, sizeof zero_flags}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.flags, 0);
    value.flags = 1;
    btsig_test_assert_error(btsig_encode_es_measurement(&value, encoded, sizeof encoded, &written), BTSIG_OUT_OF_RANGE);
    value.flags = 0;
    btsig_test_assert_error(btsig_encode_es_measurement(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof zero_flags);
    assert_memory_equal(encoded, zero_flags, sizeof zero_flags);
}

static void assert_valid_range_round_trip(const btsig_characteristic_descriptor* attached, const uint8_t* wire,
                                          size_t wire_size, double lower, double upper) {
    const btsig_context context = attached_context(attached);
    btsig_valid_range value = {0};
    uint8_t encoded[8] = {0};
    size_t written = 0;

    btsig_test_assert_error(btsig_decode_valid_range((btsig_bytes){wire, wire_size}, &context, &value), BTSIG_OK);
    assert_int_equal(value.lower_inclusive_value.kind, BTSIG_VALUE_DOUBLE);
    assert_int_equal(value.upper_inclusive_value.kind, BTSIG_VALUE_DOUBLE);
    assert_true(value.lower_inclusive_value.as.real == lower);
    assert_true(value.upper_inclusive_value.as.real == upper);
    btsig_test_assert_error(btsig_encode_valid_range(&value, &context, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, wire_size);
    assert_memory_equal(encoded, wire, wire_size);
}

static void test_valid_range_follows_temperature_humidity_and_pressure(void** state) {
    const uint8_t temperature_wire[] = {0x60, 0xF0, 0x34, 0x21};
    const uint8_t humidity_wire[] = {0xE8, 0x03, 0x28, 0x23};
    const uint8_t pressure_wire[] = {0xA0, 0xBB, 0x0D, 0x00, 0xE0, 0xC8, 0x10, 0x00};
    btsig_valid_range value = {.lower_inclusive_value = {.kind = BTSIG_VALUE_DOUBLE, .as = {.real = 1.0}}};
    (void)state;

    assert_valid_range_round_trip(btsig_characteristic_descriptor_temperature(), temperature_wire,
                                  sizeof temperature_wire, -40.00, 85.00);
    assert_valid_range_round_trip(btsig_characteristic_descriptor_humidity(), humidity_wire, sizeof humidity_wire,
                                  10.00, 90.00);
    assert_valid_range_round_trip(btsig_characteristic_descriptor_pressure(), pressure_wire, sizeof pressure_wire,
                                  90000.0, 110000.0);
    btsig_test_assert_error(
        btsig_decode_valid_range((btsig_bytes){temperature_wire, sizeof temperature_wire}, NULL, &value),
        BTSIG_INVALID_ARGUMENT);
    assert_true(value.lower_inclusive_value.as.real == 1.0);
}

static void test_attached_operand_does_not_use_characteristic_sentinels(void** state) {
    const uint8_t range_wire[] = {0x00, 0x80, 0x00, 0x80};
    const uint8_t trigger_wire[] = {0x04, 0x00, 0x80};
    const btsig_context context = attached_context(btsig_characteristic_descriptor_temperature());
    btsig_valid_range range = {0};
    btsig_es_trigger_setting trigger = {0};
    (void)state;

    btsig_test_assert_error(btsig_decode_valid_range((btsig_bytes){range_wire, sizeof range_wire}, &context, &range),
                            BTSIG_OUT_OF_RANGE);
    btsig_test_assert_error(
        btsig_decode_es_trigger_setting((btsig_bytes){trigger_wire, sizeof trigger_wire}, &context, &trigger),
        BTSIG_OUT_OF_RANGE);
}

static void assert_trigger_comparison_round_trip(const btsig_characteristic_descriptor* attached, const uint8_t* wire,
                                                 size_t wire_size, double comparison) {
    const btsig_context context = attached_context(attached);
    btsig_es_trigger_setting value = {0};
    uint8_t encoded[8] = {0};
    size_t written = 0;

    btsig_test_assert_error(btsig_decode_es_trigger_setting((btsig_bytes){wire, wire_size}, &context, &value),
                            BTSIG_OK);
    assert_int_equal(value.condition, BTSIG_CONDITION_WHILE_LESS_THAN_THE_SPECIFIED_VALUE);
    assert_int_equal(value.comparison_value.kind, BTSIG_VALUE_DOUBLE);
    assert_true(value.comparison_value.as.real == comparison);
    btsig_test_assert_error(btsig_encode_es_trigger_setting(&value, &context, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, wire_size);
    assert_memory_equal(encoded, wire, wire_size);
}

static void test_es_trigger_setting_operands_follow_condition_and_attached_format(void** state) {
    const uint8_t inactive[] = {0x00};
    const uint8_t interval[] = {0x01, 0x3C, 0x00, 0x00};
    const uint8_t temperature_wire[] = {0x04, 0x66, 0x08};
    const uint8_t humidity_wire[] = {0x04, 0x88, 0x13};
    const uint8_t pressure_wire[] = {0x04, 0x02, 0x76, 0x0F, 0x00};
    const btsig_context temperature = attached_context(btsig_characteristic_descriptor_temperature());
    btsig_es_trigger_setting value = {0};
    uint8_t encoded[sizeof interval] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(
        btsig_decode_es_trigger_setting((btsig_bytes){inactive, sizeof inactive}, &temperature, &value), BTSIG_OK);
    assert_int_equal(value.condition, BTSIG_CONDITION_TRIGGER_INACTIVE);
    assert_int_equal(value.time_interval, 0);
    btsig_test_assert_error(btsig_encode_es_trigger_setting(&value, &temperature, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof inactive);
    assert_memory_equal(encoded, inactive, sizeof inactive);

    btsig_test_assert_error(
        btsig_decode_es_trigger_setting((btsig_bytes){interval, sizeof interval}, &temperature, &value), BTSIG_OK);
    assert_int_equal(value.condition, BTSIG_CONDITION_FIXED_TIME_INTERVAL);
    assert_int_equal(value.time_interval, time_interval_seconds);
    memset(encoded, 0, sizeof encoded);
    written = 0;
    btsig_test_assert_error(btsig_encode_es_trigger_setting(&value, &temperature, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof interval);
    assert_memory_equal(encoded, interval, sizeof interval);

    assert_trigger_comparison_round_trip(btsig_characteristic_descriptor_temperature(), temperature_wire,
                                         sizeof temperature_wire, 21.50);
    assert_trigger_comparison_round_trip(btsig_characteristic_descriptor_humidity(), humidity_wire,
                                         sizeof humidity_wire, 50.00);
    assert_trigger_comparison_round_trip(btsig_characteristic_descriptor_pressure(), pressure_wire,
                                         sizeof pressure_wire, 101325.0);
}

static void assert_trigger_without_context(const uint8_t* wire, size_t wire_size, enum btsig_condition condition,
                                           uint32_t interval) {
    btsig_es_trigger_setting value = {0};
    uint8_t encoded[8] = {0};
    size_t written = 0;

    btsig_test_assert_error(btsig_decode_es_trigger_setting((btsig_bytes){wire, wire_size}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.condition, condition);
    assert_int_equal(value.time_interval, interval);
    btsig_test_assert_error(btsig_encode_es_trigger_setting(&value, NULL, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, wire_size);
    assert_memory_equal(encoded, wire, wire_size);
}

static void test_es_trigger_setting_without_operand_allows_null_context(void** state) {
    const uint8_t inactive[] = {0x00};
    const uint8_t interval[] = {0x01, 0x3C, 0x00, 0x00};
    const uint8_t no_less[] = {0x02, 0x3C, 0x00, 0x00};
    const uint8_t changed[] = {0x03};
    const uint8_t comparison[] = {0x04, 0x66, 0x08};
    btsig_es_trigger_setting value = {
        .condition = BTSIG_CONDITION_WHILE_LESS_THAN_THE_SPECIFIED_VALUE,
        .comparison_value = {.kind = BTSIG_VALUE_DOUBLE, .as = {.real = 21.50}},
    };
    uint8_t encoded[sizeof comparison] = {0};
    size_t written = 0;
    (void)state;

    assert_trigger_without_context(inactive, sizeof inactive, BTSIG_CONDITION_TRIGGER_INACTIVE, 0);
    assert_trigger_without_context(interval, sizeof interval, BTSIG_CONDITION_FIXED_TIME_INTERVAL,
                                   time_interval_seconds);
    assert_trigger_without_context(no_less, sizeof no_less, BTSIG_CONDITION_NO_LESS_THAN_THE_SPECIFIED_TIME,
                                   time_interval_seconds);
    assert_trigger_without_context(changed, sizeof changed, BTSIG_CONDITION_VALUE_CHANGED, 0);
    btsig_test_assert_error(btsig_decode_es_trigger_setting((btsig_bytes){comparison, sizeof comparison}, NULL, &value),
                            BTSIG_INVALID_ARGUMENT);
    assert_int_equal(value.condition, BTSIG_CONDITION_WHILE_LESS_THAN_THE_SPECIFIED_VALUE);
    btsig_test_assert_error(btsig_encode_es_trigger_setting(&value, NULL, encoded, sizeof encoded, &written),
                            BTSIG_INVALID_ARGUMENT);
}

static void test_lookup_accepts_32_bit_and_sig_base_128_bit_uuids(void** state) {
    const btsig_uuid uuid_16 = uuid16(client_configuration_uuid);
    const btsig_uuid uuid_32 = uuid32(client_configuration_uuid);
    btsig_uuid uuid_128 = {.kind = BTSIG_UUID_KIND_128};
    const btsig_uuid unknown = uuid16(unmapped_descriptor_uuid);
    const btsig_schema_descriptor* descriptor = NULL;
    const uint8_t wire[] = {0x03, 0x00};
    btsig_client_characteristic_configuration value = {0};
    uint8_t encoded[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_uuid_expand(&uuid_16, uuid_128.as.u128);
    btsig_test_assert_error(btsig_gatt_descriptor_by_uuid(&uuid_32, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, client_configuration_uuid);
    btsig_test_assert_error(btsig_gatt_descriptor_by_uuid(&uuid_128, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, client_configuration_uuid);
    btsig_test_assert_error(btsig_gatt_descriptor_by_uuid(&unknown, &descriptor), BTSIG_UNKNOWN_UUID);
    btsig_test_assert_error(
        btsig_decode_gatt_descriptor(&uuid_128, (btsig_bytes){wire, sizeof wire}, NULL, &value, sizeof value),
        BTSIG_OK);
    assert_int_equal(value.characteristic_configuration_bits, BTSIG_CHARACTERISTIC_CONFIGURATION_BITS_NOTIFICATION |
                                                                  BTSIG_CHARACTERISTIC_CONFIGURATION_BITS_INDICATION);
    btsig_test_assert_error(
        btsig_encode_gatt_descriptor(&uuid_32, &value, sizeof value, NULL, encoded, sizeof encoded, &written),
        BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_client_characteristic_configuration_round_trip),
        cmocka_unit_test(test_characteristic_user_description_round_trip),
        cmocka_unit_test(test_es_configuration_round_trip),
        cmocka_unit_test(test_es_measurement_round_trip_and_uncertainty_not_available),
        cmocka_unit_test(test_es_measurement_rejects_rfu_flags),
        cmocka_unit_test(test_valid_range_follows_temperature_humidity_and_pressure),
        cmocka_unit_test(test_attached_operand_does_not_use_characteristic_sentinels),
        cmocka_unit_test(test_es_trigger_setting_operands_follow_condition_and_attached_format),
        cmocka_unit_test(test_es_trigger_setting_without_operand_allows_null_context),
        cmocka_unit_test(test_lookup_accepts_32_bit_and_sig_base_128_bit_uuids),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
