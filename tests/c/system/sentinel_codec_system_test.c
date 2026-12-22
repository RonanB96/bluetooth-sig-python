#include "btsig/battery_level.h"
#include "btsig/date_of_birth.h"
#include "btsig/humidity.h"
#include "btsig/latitude.h"
#include "btsig/longitude.h"
#include "btsig/pressure.h"
#include "btsig/temperature.h"
#include "btsig/temperature_range.h"

#include <string.h>

#include "test_support.h"

static void test_temperature_not_known_round_trip(void** state) {
    const uint8_t not_known[] = {0x00, 0x80};
    const uint8_t measurement[] = {0x66, 0x08};
    btsig_temperature value = {.temperature = 1.0};
    uint8_t encoded[2] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){not_known, sizeof not_known}, NULL, &value),
                            BTSIG_NOT_KNOWN);
    assert_true(value.temperature == 1.0);
    btsig_test_assert_error(btsig_encode_sentinel_temperature(BTSIG_NOT_KNOWN, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof not_known);
    assert_memory_equal(encoded, not_known, sizeof not_known);
    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){encoded, written}, NULL, &value), BTSIG_NOT_KNOWN);

    btsig_test_assert_error(btsig_decode_temperature((btsig_bytes){measurement, sizeof measurement}, NULL, &value),
                            BTSIG_OK);
    assert_true(value.temperature == 21.50);
    memset(encoded, 0, sizeof encoded);
    written = 0;
    btsig_test_assert_error(btsig_encode_temperature(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof measurement);
    assert_memory_equal(encoded, measurement, sizeof measurement);
}

static void test_humidity_not_known_round_trip(void** state) {
    const uint8_t not_known[] = {0xFF, 0xFF};
    const uint8_t measurement[] = {0x94, 0x11};
    btsig_humidity value = {.humidity = 1.0};
    uint8_t encoded[2] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){not_known, sizeof not_known}, NULL, &value),
                            BTSIG_NOT_KNOWN);
    assert_true(value.humidity == 1.0);
    btsig_test_assert_error(btsig_encode_sentinel_humidity(BTSIG_NOT_KNOWN, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof not_known);
    assert_memory_equal(encoded, not_known, sizeof not_known);
    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){encoded, written}, NULL, &value), BTSIG_NOT_KNOWN);

    btsig_test_assert_error(btsig_decode_humidity((btsig_bytes){measurement, sizeof measurement}, NULL, &value),
                            BTSIG_OK);
    assert_true(value.humidity == 45.00);
    memset(encoded, 0, sizeof encoded);
    written = 0;
    btsig_test_assert_error(btsig_encode_humidity(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof measurement);
    assert_memory_equal(encoded, measurement, sizeof measurement);
}

static void test_undeclared_sentinel_status_fails(void** state) {
    uint8_t encoded[4] = {0xAA, 0xAA, 0xAA, 0xAA};
    const uint8_t unchanged[4] = {0xAA, 0xAA, 0xAA, 0xAA};
    size_t written = 19;
    (void)state;

    btsig_test_assert_error(btsig_encode_sentinel_temperature(BTSIG_NOT_VALID, encoded, sizeof encoded, &written),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(written, 19);
    assert_memory_equal(encoded, unchanged, sizeof encoded);
}

static void test_latitude_not_configured_round_trip(void** state) {
    const uint8_t not_configured[] = {0x00, 0x00, 0x00, 0x80};
    btsig_latitude value = {.latitude = 1};
    uint8_t encoded[4] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_latitude((btsig_bytes){not_configured, sizeof not_configured}, NULL, &value),
                            BTSIG_NOT_CONFIGURED);
    assert_int_equal(value.latitude, 1);
    btsig_test_assert_error(btsig_encode_sentinel_latitude(BTSIG_NOT_CONFIGURED, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof not_configured);
    assert_memory_equal(encoded, not_configured, sizeof not_configured);
    btsig_test_assert_error(btsig_decode_latitude((btsig_bytes){encoded, written}, NULL, &value), BTSIG_NOT_CONFIGURED);
}

static void test_longitude_not_configured_round_trip(void** state) {
    const uint8_t not_configured[] = {0x00, 0x00, 0x00, 0x80};
    btsig_longitude value = {.longitude = 1};
    uint8_t encoded[4] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_longitude((btsig_bytes){not_configured, sizeof not_configured}, NULL, &value),
                            BTSIG_NOT_CONFIGURED);
    assert_int_equal(value.longitude, 1);
    btsig_test_assert_error(btsig_encode_sentinel_longitude(BTSIG_NOT_CONFIGURED, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof not_configured);
    assert_memory_equal(encoded, not_configured, sizeof not_configured);
    btsig_test_assert_error(btsig_decode_longitude((btsig_bytes){encoded, written}, NULL, &value),
                            BTSIG_NOT_CONFIGURED);
}

static void test_date_of_birth_unknown_year_known_day(void** state) {
    const uint8_t wire[] = {0x00, 0x00, 0x01, 0x0F};
    const uint8_t invalid_day[] = {0x00, 0x00, 0x01, 0x63};
    btsig_date_of_birth value = {
        .year = 0,
        .month = BTSIG_MONTH_JANUARY,
        .day = 15,
    };
    btsig_date_of_birth decoded = {
        .year = 1999,
        .month = BTSIG_MONTH_DECEMBER,
        .day = 31,
    };
    uint8_t encoded[4] = {0};
    uint8_t untouched[4] = {0xAA, 0xAA, 0xAA, 0xAA};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_encode_date_of_birth(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);

    memset(encoded, 0, sizeof encoded);
    written = 0;
    btsig_test_assert_error(
        btsig_encode_sentinel_date_of_birth(BTSIG_NOT_KNOWN, &value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);

    written = 19;
    btsig_test_assert_error(btsig_encode_date_of_birth(BTSIG_NOT_KNOWN, NULL, untouched, sizeof untouched, &written),
                            BTSIG_INVALID_ARGUMENT);
    assert_int_equal(written, 19);

    btsig_test_assert_error(btsig_decode_date_of_birth((btsig_bytes){wire, sizeof wire}, NULL, &decoded),
                            BTSIG_NOT_KNOWN);
    assert_int_equal(decoded.year, 0);
    assert_int_equal(decoded.month, BTSIG_MONTH_JANUARY);
    assert_int_equal(decoded.day, 15);

    memset(encoded, 0, sizeof encoded);
    written = 0;
    btsig_test_assert_error(btsig_encode_date_of_birth(BTSIG_OK, &decoded, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, wire, sizeof wire);
    written = 0;
    btsig_test_assert_error(btsig_encode_date_of_birth(BTSIG_NOT_KNOWN, &decoded, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, wire, sizeof wire);

    decoded.year = 1999;
    decoded.month = BTSIG_MONTH_DECEMBER;
    decoded.day = 31;
    btsig_test_assert_error(btsig_decode_date_of_birth((btsig_bytes){invalid_day, sizeof invalid_day}, NULL, &decoded),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(decoded.year, 1999);
    assert_int_equal(decoded.day, 31);
}

static void test_temperature_range_unknown_minimum_known_maximum(void** state) {
    const uint8_t wire[] = {0x00, 0x80, 0x66, 0x08};
    btsig_temperature_range value = {
        .minimum = -327.68,
        .maximum = 21.50,
    };
    btsig_temperature_range decoded = {
        .minimum = 1.0,
        .maximum = 2.0,
    };
    uint8_t encoded[4] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_encode_temperature_range(BTSIG_NOT_KNOWN, &value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);

    btsig_test_assert_error(btsig_decode_temperature_range((btsig_bytes){wire, sizeof wire}, NULL, &decoded),
                            BTSIG_NOT_KNOWN);
    assert_true(decoded.minimum == -327.68);
    assert_true(decoded.maximum == 21.50);

    memset(encoded, 0, sizeof encoded);
    written = 0;
    btsig_test_assert_error(
        btsig_encode_temperature_range(BTSIG_NOT_KNOWN, &decoded, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, wire, sizeof wire);

    written = 0;
    btsig_test_assert_error(btsig_encode_temperature_range(BTSIG_NOT_KNOWN, NULL, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(encoded[0], 0x00);
    assert_int_equal(encoded[1], 0x80);
    assert_int_equal(encoded[2], 0x00);
    assert_int_equal(encoded[3], 0x80);
}

static void test_numeric_measurement_encode_matches_wire(void** state) {
    const uint8_t pressure_wire[] = {0x10, 0x27, 0x00, 0x00};
    const uint8_t battery_wire[] = {0x57};
    btsig_pressure pressure = {0};
    btsig_battery_level battery = {0};
    uint8_t encoded[4] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_pressure((btsig_bytes){pressure_wire, sizeof pressure_wire}, NULL, &pressure),
                            BTSIG_OK);
    assert_true(pressure.pressure == 1000.0);
    btsig_test_assert_error(btsig_encode_pressure(&pressure, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof pressure_wire);
    assert_memory_equal(encoded, pressure_wire, sizeof pressure_wire);

    btsig_test_assert_error(
        btsig_decode_battery_level((btsig_bytes){battery_wire, sizeof battery_wire}, NULL, &battery), BTSIG_OK);
    assert_int_equal(battery.battery_level, 87);
    written = 0;
    btsig_test_assert_error(btsig_encode_battery_level(&battery, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof battery_wire);
    assert_memory_equal(encoded, battery_wire, sizeof battery_wire);
}

static void test_date_of_birth_sentinel_rejects_null_value(void** state) {
    uint8_t encoded[4] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(
        btsig_encode_sentinel_date_of_birth(BTSIG_NOT_KNOWN, NULL, encoded, sizeof encoded, &written),
        BTSIG_INVALID_ARGUMENT);
}

static void test_mixed_field_sentinel_keeps_measurement_fields(void** state) {
    const uint8_t mixed[] = {0x00, 0x00, 0x06, 0x0F};
    btsig_date_of_birth value = {.year = 0, .month = 6, .day = 15};
    uint8_t encoded[4] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(
        btsig_encode_sentinel_date_of_birth(BTSIG_NOT_KNOWN, &value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof mixed);
    assert_memory_equal(encoded, mixed, sizeof mixed);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_temperature_not_known_round_trip),
        cmocka_unit_test(test_humidity_not_known_round_trip),
        cmocka_unit_test(test_latitude_not_configured_round_trip),
        cmocka_unit_test(test_longitude_not_configured_round_trip),
        cmocka_unit_test(test_undeclared_sentinel_status_fails),
        cmocka_unit_test(test_date_of_birth_unknown_year_known_day),
        cmocka_unit_test(test_temperature_range_unknown_minimum_known_maximum),
        cmocka_unit_test(test_numeric_measurement_encode_matches_wire),
        cmocka_unit_test(test_date_of_birth_sentinel_rejects_null_value),
        cmocka_unit_test(test_mixed_field_sentinel_keeps_measurement_fields),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
