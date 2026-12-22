#include "btsig/co2_concentration.h"
#include "btsig/temperature.h"
#include "btsig/voc_concentration.h"

#include <string.h>

#include "test_support.h"

static void test_co2_numeric_and_sentinel_vectors(void** state) {
    const uint8_t zero[] = {0x00, 0x00};
    const uint8_t maximum[] = {0xFD, 0xFF};
    const uint8_t or_greater[] = {0xFE, 0xFF};
    const uint8_t not_known[] = {0xFF, 0xFF};
    const uint8_t extra[] = {0x00, 0x00, 0x00};
    btsig_co2_concentration value = {.co2_concentration = 7};
    uint8_t encoded[2] = {0};
    uint8_t short_out[1] = {0xAA};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){zero, sizeof zero}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.co2_concentration, 0);
    btsig_test_assert_error(btsig_encode_co2_concentration(BTSIG_OK, &value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof zero);
    assert_memory_equal(encoded, zero, sizeof zero);

    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){maximum, sizeof maximum}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.co2_concentration, 65533);
    written = 0;
    btsig_test_assert_error(btsig_encode_co2_concentration(BTSIG_OK, &value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, maximum, sizeof maximum);

    value.co2_concentration = 7;
    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){or_greater, sizeof or_greater}, NULL, &value),
                            BTSIG_OR_GREATER);
    assert_int_equal(value.co2_concentration, 7);
    written = 0;
    btsig_test_assert_error(btsig_encode_co2_concentration(BTSIG_OR_GREATER, NULL, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof or_greater);
    assert_memory_equal(encoded, or_greater, sizeof or_greater);

    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){not_known, sizeof not_known}, NULL, &value),
                            BTSIG_NOT_KNOWN);
    assert_int_equal(value.co2_concentration, 7);
    written = 0;
    btsig_test_assert_error(btsig_encode_co2_concentration(BTSIG_NOT_KNOWN, NULL, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, not_known, sizeof not_known);

    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){NULL, 0}, NULL, &value),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value.co2_concentration, 7);
    btsig_test_assert_error(btsig_decode_co2_concentration((btsig_bytes){extra, sizeof extra}, NULL, &value),
                            BTSIG_LENGTH_MISMATCH);
    assert_int_equal(value.co2_concentration, 7);

    written = 19;
    value.co2_concentration = 0;
    btsig_test_assert_error(btsig_encode_co2_concentration(BTSIG_OK, &value, short_out, sizeof short_out, &written),
                            BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(written, 19);
    assert_int_equal(short_out[0], 0xAA);
    btsig_test_assert_error(
        btsig_encode_co2_concentration(BTSIG_NOT_KNOWN, NULL, short_out, sizeof short_out, &written),
        BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(written, 19);
}

static void test_voc_numeric_and_sentinel_vectors(void** state) {
    const uint8_t zero[] = {0x00, 0x00};
    const uint8_t maximum[] = {0xFD, 0xFF};
    const uint8_t or_greater[] = {0xFE, 0xFF};
    const uint8_t not_known[] = {0xFF, 0xFF};
    const uint8_t extra[] = {0x00, 0x00, 0x00};
    btsig_voc_concentration value = {.voc_concentration = 7};
    uint8_t encoded[2] = {0};
    uint8_t short_out[1] = {0xAA};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){zero, sizeof zero}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.voc_concentration, 0);
    btsig_test_assert_error(btsig_encode_voc_concentration(BTSIG_OK, &value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof zero);
    assert_memory_equal(encoded, zero, sizeof zero);

    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){maximum, sizeof maximum}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.voc_concentration, 65533);
    written = 0;
    btsig_test_assert_error(btsig_encode_voc_concentration(BTSIG_OK, &value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, maximum, sizeof maximum);

    value.voc_concentration = 7;
    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){or_greater, sizeof or_greater}, NULL, &value),
                            BTSIG_OR_GREATER);
    assert_int_equal(value.voc_concentration, 7);
    written = 0;
    btsig_test_assert_error(btsig_encode_voc_concentration(BTSIG_OR_GREATER, NULL, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof or_greater);
    assert_memory_equal(encoded, or_greater, sizeof or_greater);

    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){not_known, sizeof not_known}, NULL, &value),
                            BTSIG_NOT_KNOWN);
    assert_int_equal(value.voc_concentration, 7);
    written = 0;
    btsig_test_assert_error(btsig_encode_voc_concentration(BTSIG_NOT_KNOWN, NULL, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, not_known, sizeof not_known);

    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){NULL, 0}, NULL, &value),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value.voc_concentration, 7);
    btsig_test_assert_error(btsig_decode_voc_concentration((btsig_bytes){extra, sizeof extra}, NULL, &value),
                            BTSIG_LENGTH_MISMATCH);
    assert_int_equal(value.voc_concentration, 7);

    written = 19;
    value.voc_concentration = 0;
    btsig_test_assert_error(btsig_encode_voc_concentration(BTSIG_OK, &value, short_out, sizeof short_out, &written),
                            BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(written, 19);
    assert_int_equal(short_out[0], 0xAA);
    btsig_test_assert_error(
        btsig_encode_voc_concentration(BTSIG_NOT_KNOWN, NULL, short_out, sizeof short_out, &written),
        BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(written, 19);
}

static void test_or_greater_status_and_own_sentinel_raw(void** state) {
    btsig_temperature temperature = {.temperature = 21.50};
    btsig_co2_concentration co2 = {.co2_concentration = 65534};
    uint8_t encoded[2] = {0xAA, 0xAA};
    const uint8_t unchanged[2] = {0xAA, 0xAA};
    const uint8_t or_greater[] = {0xFE, 0xFF};
    size_t written = 19;
    (void)state;

    btsig_test_assert_error(btsig_encode_temperature(BTSIG_OR_GREATER, &temperature, encoded, sizeof encoded, &written),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(written, 19);
    assert_memory_equal(encoded, unchanged, sizeof encoded);

    written = 0;
    btsig_test_assert_error(btsig_encode_co2_concentration(BTSIG_OK, &co2, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof or_greater);
    assert_memory_equal(encoded, or_greater, sizeof or_greater);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_co2_numeric_and_sentinel_vectors),
        cmocka_unit_test(test_voc_numeric_and_sentinel_vectors),
        cmocka_unit_test(test_or_greater_status_and_own_sentinel_raw),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
