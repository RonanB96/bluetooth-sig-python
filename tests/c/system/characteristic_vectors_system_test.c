#include "btsig/battery_level.h"
#include "btsig/co2_concentration.h"
#include "btsig/humidity.h"
#include "btsig/pressure.h"
#include "btsig/temperature.h"
#include "btsig/voc_concentration.h"

#include "test_support.h"

enum {
    temperature_octets = 2,
    humidity_octets = 2,
    pressure_octets = 4,
    battery_level_octets = 1,
    concentration_octets = 2,
};

static const double scaled_epsilon = 1e-9;

static void assert_encode_preserves_on_failure(btsig_error error, const size_t* written, const uint8_t* encoded,
                                               const uint8_t* unchanged, size_t size) {
    btsig_test_assert_error(error, BTSIG_OUT_OF_RANGE);
    assert_int_equal(*written, 19);
    assert_memory_equal(encoded, unchanged, size);
}

static void test_temperature_numeric_vectors(void** state) {
    const uint8_t minimum[] = {0x4D, 0x95};
    const uint8_t zero[] = {0x00, 0x00};
    const uint8_t sample[] = {0x29, 0x09};
    const uint8_t maximum[] = {0xFF, 0x7F};
    btsig_temperature value = {0};
    uint8_t encoded[temperature_octets] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){minimum, sizeof minimum}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.temperature, -273.15, scaled_epsilon);
    btsig_test_assert_error(btsig_encode_temperature(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof minimum);
    assert_memory_equal(encoded, minimum, sizeof minimum);

    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){zero, sizeof zero}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.temperature, 0.00, scaled_epsilon);
    written = 0;
    btsig_test_assert_error(btsig_encode_temperature(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, zero, sizeof zero);

    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){sample, sizeof sample}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.temperature, 23.45, scaled_epsilon);
    written = 0;
    btsig_test_assert_error(btsig_encode_temperature(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, sample, sizeof sample);

    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){maximum, sizeof maximum}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.temperature, 327.67, scaled_epsilon);
    written = 0;
    btsig_test_assert_error(btsig_encode_temperature(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, maximum, sizeof maximum);
}

static void test_temperature_not_known_and_prohibited(void** state) {
    const uint8_t not_known[] = {0x00, 0x80};
    const uint8_t below_minimum[] = {0x4C, 0x95};
    const uint8_t prohibited[] = {0x01, 0x80};
    const uint8_t extra[] = {0x00, 0x00, 0x00};
    btsig_temperature value = {.temperature = 12.34};
    btsig_temperature below = {.temperature = -273.16};
    btsig_temperature above = {.temperature = 327.68};
    uint8_t encoded[temperature_octets] = {0xAA, 0xAA};
    const uint8_t unchanged[temperature_octets] = {0xAA, 0xAA};
    size_t written = 19;
    (void)state;

    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){not_known, sizeof not_known}, NULL, &value),
                            BTSIG_NOT_KNOWN);
    assert_float_equal(value.temperature, 12.34, 0.0);
    written = 0;
    btsig_test_assert_error(btsig_encode_sentinel_temperature(BTSIG_NOT_KNOWN, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof not_known);
    assert_memory_equal(encoded, not_known, sizeof not_known);
    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){encoded, written}, NULL, &value), BTSIG_NOT_KNOWN);

    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){below_minimum, sizeof below_minimum}, NULL, &value),
                            BTSIG_OUT_OF_RANGE);
    assert_float_equal(value.temperature, 12.34, 0.0);
    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){prohibited, sizeof prohibited}, NULL, &value),
                            BTSIG_OUT_OF_RANGE);
    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){NULL, 0}, NULL, &value), BTSIG_INSUFFICIENT_DATA);
    assert_float_equal(value.temperature, 12.34, 0.0);
    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){extra, sizeof extra}, NULL, &value),
                            BTSIG_LENGTH_MISMATCH);
    assert_float_equal(value.temperature, 12.34, 0.0);

    encoded[0] = 0xAA;
    encoded[1] = 0xAA;
    written = 19;
    assert_encode_preserves_on_failure(btsig_encode_temperature(&below, encoded, sizeof encoded, &written), &written,
                                       encoded, unchanged, sizeof encoded);
    written = 19;
    assert_encode_preserves_on_failure(btsig_encode_temperature(&above, encoded, sizeof encoded, &written), &written,
                                       encoded, unchanged, sizeof encoded);
    written = 19;
    assert_encode_preserves_on_failure(
        btsig_encode_sentinel_temperature(BTSIG_OR_GREATER, encoded, sizeof encoded, &written), &written, encoded,
        unchanged, sizeof encoded);
}

static void test_humidity_numeric_vectors(void** state) {
    const uint8_t minimum[] = {0x00, 0x00};
    const uint8_t sample[] = {0x5A, 0x18};
    const uint8_t maximum[] = {0x10, 0x27};
    btsig_humidity value = {0};
    uint8_t encoded[humidity_octets] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){minimum, sizeof minimum}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.humidity, 0.00, scaled_epsilon);
    btsig_test_assert_error(btsig_encode_humidity(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof minimum);
    assert_memory_equal(encoded, minimum, sizeof minimum);

    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){sample, sizeof sample}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.humidity, 62.34, scaled_epsilon);
    written = 0;
    btsig_test_assert_error(btsig_encode_humidity(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, sample, sizeof sample);

    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){maximum, sizeof maximum}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.humidity, 100.00, scaled_epsilon);
    written = 0;
    btsig_test_assert_error(btsig_encode_humidity(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, maximum, sizeof maximum);
}

static void test_humidity_not_known_and_prohibited(void** state) {
    const uint8_t not_known[] = {0xFF, 0xFF};
    const uint8_t above_maximum[] = {0x11, 0x27};
    const uint8_t extra[] = {0x00, 0x00, 0x00};
    btsig_humidity value = {.humidity = 12.34};
    btsig_humidity above = {.humidity = 100.01};
    uint8_t encoded[humidity_octets] = {0xAA, 0xAA};
    const uint8_t unchanged[humidity_octets] = {0xAA, 0xAA};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){not_known, sizeof not_known}, NULL, &value),
                            BTSIG_NOT_KNOWN);
    assert_float_equal(value.humidity, 12.34, 0.0);
    btsig_test_assert_error(btsig_encode_sentinel_humidity(BTSIG_NOT_KNOWN, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof not_known);
    assert_memory_equal(encoded, not_known, sizeof not_known);
    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){encoded, written}, NULL, &value), BTSIG_NOT_KNOWN);

    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){above_maximum, sizeof above_maximum}, NULL, &value),
                            BTSIG_OUT_OF_RANGE);
    assert_float_equal(value.humidity, 12.34, 0.0);
    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){NULL, 0}, NULL, &value), BTSIG_INSUFFICIENT_DATA);
    assert_float_equal(value.humidity, 12.34, 0.0);
    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){extra, sizeof extra}, NULL, &value),
                            BTSIG_LENGTH_MISMATCH);
    assert_float_equal(value.humidity, 12.34, 0.0);

    encoded[0] = 0xAA;
    encoded[1] = 0xAA;
    written = 19;
    assert_encode_preserves_on_failure(btsig_encode_humidity(&above, encoded, sizeof encoded, &written), &written,
                                       encoded, unchanged, sizeof encoded);
    written = 19;
    assert_encode_preserves_on_failure(
        btsig_encode_sentinel_humidity(BTSIG_NOT_VALID, encoded, sizeof encoded, &written), &written, encoded,
        unchanged, sizeof encoded);
}

static void test_pressure_numeric_vectors(void** state) {
    const uint8_t zero[] = {0x00, 0x00, 0x00, 0x00};
    const uint8_t sample[] = {0x95, 0xD0, 0x03, 0x00};
    const uint8_t wire_maximum[] = {0xFF, 0xFF, 0xFF, 0xFF};
    const uint8_t extra[] = {0x00, 0x00, 0x00, 0x00, 0x00};
    btsig_pressure value = {.pressure = 1.0};
    btsig_pressure negative = {.pressure = -0.1};
    uint8_t encoded[pressure_octets] = {0};
    uint8_t rejected[pressure_octets] = {0xAA, 0xAA, 0xAA, 0xAA};
    const uint8_t unchanged[pressure_octets] = {0xAA, 0xAA, 0xAA, 0xAA};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_pressure((btsig_bytes){zero, sizeof zero}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.pressure, 0.0, scaled_epsilon);
    btsig_test_assert_error(btsig_encode_pressure(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof zero);
    assert_memory_equal(encoded, zero, sizeof zero);

    btsig_test_assert_error(btsig_decode_pressure((btsig_bytes){sample, sizeof sample}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.pressure, 25000.5, scaled_epsilon);
    written = 0;
    btsig_test_assert_error(btsig_encode_pressure(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, sample, sizeof sample);

    // YAML declares no allowed-range sentence, so the uint32 wire maximum stays a measurement.
    btsig_test_assert_error(btsig_decode_pressure((btsig_bytes){wire_maximum, sizeof wire_maximum}, NULL, &value),
                            BTSIG_OK);
    assert_float_equal(value.pressure, 429496729.5, scaled_epsilon);
    written = 0;
    btsig_test_assert_error(btsig_encode_pressure(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, wire_maximum, sizeof wire_maximum);

    value.pressure = 1.0;
    btsig_test_assert_error(btsig_decode_pressure((btsig_bytes){NULL, 0}, NULL, &value), BTSIG_INSUFFICIENT_DATA);
    assert_float_equal(value.pressure, 1.0, 0.0);
    btsig_test_assert_error(btsig_decode_pressure((btsig_bytes){extra, sizeof extra}, NULL, &value),
                            BTSIG_LENGTH_MISMATCH);
    assert_float_equal(value.pressure, 1.0, 0.0);

    written = 19;
    assert_encode_preserves_on_failure(btsig_encode_pressure(&negative, rejected, sizeof rejected, &written), &written,
                                       rejected, unchanged, sizeof rejected);
}

static void test_battery_level_numeric_vectors(void** state) {
    const uint8_t zero[] = {0x00};
    const uint8_t sample[] = {0x2A};
    const uint8_t full[] = {0x64};
    const uint8_t reserved[] = {0x65};
    const uint8_t reserved_max[] = {0xFF};
    const uint8_t extra[] = {0x00, 0x00};
    btsig_battery_level value = {.battery_level = 7};
    btsig_battery_level reserved_value = {.battery_level = 101};
    uint8_t encoded[battery_level_octets] = {0};
    uint8_t rejected[battery_level_octets] = {0xAA};
    const uint8_t unchanged[battery_level_octets] = {0xAA};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){zero, sizeof zero}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.battery_level, 0);
    btsig_test_assert_error(btsig_encode_battery_level(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof zero);
    assert_memory_equal(encoded, zero, sizeof zero);

    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){sample, sizeof sample}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.battery_level, 42);
    written = 0;
    btsig_test_assert_error(btsig_encode_battery_level(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, sample, sizeof sample);

    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){full, sizeof full}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.battery_level, 100);
    written = 0;
    btsig_test_assert_error(btsig_encode_battery_level(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, full, sizeof full);

    value.battery_level = 7;
    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){reserved, sizeof reserved}, NULL, &value),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(value.battery_level, 7);
    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){reserved_max, sizeof reserved_max}, NULL, &value),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(value.battery_level, 7);
    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){NULL, 0}, NULL, &value), BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value.battery_level, 7);
    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){extra, sizeof extra}, NULL, &value),
                            BTSIG_LENGTH_MISMATCH);
    assert_int_equal(value.battery_level, 7);

    written = 19;
    assert_encode_preserves_on_failure(btsig_encode_battery_level(&reserved_value, rejected, sizeof rejected, &written),
                                       &written, rejected, unchanged, sizeof rejected);
}

static void test_co2_concentration_vectors(void** state) {
    const uint8_t minimum[] = {0x00, 0x00};
    const uint8_t sample[] = {0x9C, 0x01};
    const uint8_t maximum[] = {0xFD, 0xFF};
    const uint8_t or_greater[] = {0xFE, 0xFF};
    const uint8_t not_known[] = {0xFF, 0xFF};
    const uint8_t extra[] = {0x00, 0x00, 0x00};
    btsig_co2_concentration value = {.co2_concentration = 7};
    btsig_co2_concentration undeclared = {.co2_concentration = 65534};
    uint8_t encoded[concentration_octets] = {0};
    uint8_t rejected[concentration_octets] = {0xAA, 0xAA};
    const uint8_t unchanged[concentration_octets] = {0xAA, 0xAA};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){minimum, sizeof minimum}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.co2_concentration, 0);
    btsig_test_assert_error(btsig_encode_co2_concentration(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, minimum, sizeof minimum);

    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){sample, sizeof sample}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.co2_concentration, 412);
    written = 0;
    btsig_test_assert_error(btsig_encode_co2_concentration(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, sample, sizeof sample);

    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){maximum, sizeof maximum}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.co2_concentration, 65533);
    written = 0;
    btsig_test_assert_error(btsig_encode_co2_concentration(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, maximum, sizeof maximum);

    value.co2_concentration = 7;
    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){or_greater, sizeof or_greater}, NULL, &value),
                            BTSIG_OR_GREATER);
    assert_int_equal(value.co2_concentration, 7);
    written = 0;
    btsig_test_assert_error(
        btsig_encode_sentinel_co2_concentration(BTSIG_OR_GREATER, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, or_greater, sizeof or_greater);

    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){not_known, sizeof not_known}, NULL, &value),
                            BTSIG_NOT_KNOWN);
    written = 0;
    btsig_test_assert_error(btsig_encode_sentinel_co2_concentration(BTSIG_NOT_KNOWN, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, not_known, sizeof not_known);

    value.co2_concentration = 7;
    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){NULL, 0}, NULL, &value),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value.co2_concentration, 7);
    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){extra, sizeof extra}, NULL, &value),
                            BTSIG_LENGTH_MISMATCH);
    assert_int_equal(value.co2_concentration, 7);

    written = 19;
    assert_encode_preserves_on_failure(btsig_encode_co2_concentration(&undeclared, rejected, sizeof rejected, &written),
                                       &written, rejected, unchanged, sizeof rejected);
}

static void test_voc_concentration_vectors(void** state) {
    const uint8_t minimum[] = {0x00, 0x00};
    const uint8_t sample[] = {0xB4, 0x00};
    const uint8_t maximum[] = {0xFD, 0xFF};
    const uint8_t or_greater[] = {0xFE, 0xFF};
    const uint8_t not_known[] = {0xFF, 0xFF};
    const uint8_t extra[] = {0x00, 0x00, 0x00};
    btsig_voc_concentration value = {.voc_concentration = 7};
    btsig_voc_concentration undeclared = {.voc_concentration = 65534};
    uint8_t encoded[concentration_octets] = {0};
    uint8_t rejected[concentration_octets] = {0xAA, 0xAA};
    const uint8_t unchanged[concentration_octets] = {0xAA, 0xAA};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){minimum, sizeof minimum}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.voc_concentration, 0);
    btsig_test_assert_error(btsig_encode_voc_concentration(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, minimum, sizeof minimum);

    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){sample, sizeof sample}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.voc_concentration, 180);
    written = 0;
    btsig_test_assert_error(btsig_encode_voc_concentration(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, sample, sizeof sample);

    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){maximum, sizeof maximum}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.voc_concentration, 65533);
    written = 0;
    btsig_test_assert_error(btsig_encode_voc_concentration(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, maximum, sizeof maximum);

    value.voc_concentration = 7;
    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){or_greater, sizeof or_greater}, NULL, &value),
                            BTSIG_OR_GREATER);
    assert_int_equal(value.voc_concentration, 7);
    written = 0;
    btsig_test_assert_error(
        btsig_encode_sentinel_voc_concentration(BTSIG_OR_GREATER, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, or_greater, sizeof or_greater);

    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){not_known, sizeof not_known}, NULL, &value),
                            BTSIG_NOT_KNOWN);
    written = 0;
    btsig_test_assert_error(btsig_encode_sentinel_voc_concentration(BTSIG_NOT_KNOWN, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, not_known, sizeof not_known);

    value.voc_concentration = 7;
    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){NULL, 0}, NULL, &value),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value.voc_concentration, 7);
    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){extra, sizeof extra}, NULL, &value),
                            BTSIG_LENGTH_MISMATCH);
    assert_int_equal(value.voc_concentration, 7);

    written = 19;
    assert_encode_preserves_on_failure(btsig_encode_voc_concentration(&undeclared, rejected, sizeof rejected, &written),
                                       &written, rejected, unchanged, sizeof rejected);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_temperature_numeric_vectors), cmocka_unit_test(test_temperature_not_known_and_prohibited),
        cmocka_unit_test(test_humidity_numeric_vectors),    cmocka_unit_test(test_humidity_not_known_and_prohibited),
        cmocka_unit_test(test_pressure_numeric_vectors),    cmocka_unit_test(test_battery_level_numeric_vectors),
        cmocka_unit_test(test_co2_concentration_vectors),   cmocka_unit_test(test_voc_concentration_vectors),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
