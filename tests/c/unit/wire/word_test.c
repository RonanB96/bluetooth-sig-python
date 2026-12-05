#include "btsig/schema/field.h"
#include "btsig/types/uint128.h"
#include "btsig/wire/word.h"

#include "test_support.h"

static void test_type_properties(void** state) {
    (void)state;
    assert_int_equal(btsig_wire_width(BTSIG_WIRE_SINT24), 3);
    assert_int_equal(btsig_wire_width(BTSIG_WIRE_FLOAT32), 4);
    assert_int_equal(btsig_wire_width(BTSIG_WIRE_UINT128), 16);
    assert_int_equal(btsig_wire_width(0xff), 0);
    assert_true(btsig_wire_is_signed(BTSIG_WIRE_SINT16));
    assert_false(btsig_wire_is_signed(BTSIG_WIRE_UINT16));
    assert_true(btsig_wire_is_real(BTSIG_WIRE_MEDFLOAT32));
}

static void test_read_little_endian_and_sign(void** state) {
    const uint8_t negative[] = {0x00, 0x00, 0x80};
    const uint8_t unsigned_value[] = {0x78, 0x56, 0x34, 0x12};
    int64_t raw = 0;
    (void)state;
    btsig_test_assert_error(btsig_wire_read(negative, sizeof negative, BTSIG_WIRE_SINT24, &raw), BTSIG_OK);
    assert_int_equal(raw, INT64_C(-8388608));
    btsig_test_assert_error(btsig_wire_read(unsigned_value, sizeof unsigned_value, BTSIG_WIRE_UINT32, &raw), BTSIG_OK);
    assert_int_equal(raw, INT64_C(0x12345678));
}

static void test_read_failures_and_write(void** state) {
    const uint8_t too_large[] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
    uint8_t out[] = {0xaa, 0xaa, 0xaa, 0xaa};
    const uint8_t expected[] = {0x56, 0x34, 0x12, 0xaa};
    int64_t raw = 9;
    (void)state;
    btsig_test_assert_error(btsig_wire_read(too_large, 8, BTSIG_WIRE_UINT64, &raw), BTSIG_OUT_OF_RANGE);
    assert_int_equal(raw, 9);
    btsig_test_assert_error(btsig_wire_read(out, 1, BTSIG_WIRE_UINT16, &raw), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_wire_write(out, 3, INT64_C(0x123456)), BTSIG_OK);
    assert_memory_equal(out, expected, sizeof out);
    btsig_test_assert_error(btsig_wire_write(NULL, 1, 0), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_wire_write(out, 9, 0), BTSIG_INVALID_ARGUMENT);
}

static void test_uint128_round_trip(void** state) {
    const uint8_t wire[BTSIG_UINT128_OCTETS] = {0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08,
                                                0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f, 0x10};
    uint8_t out[BTSIG_UINT128_OCTETS];
    btsig_uint128 stored;
    (void)state;
    btsig_test_assert_error(btsig_wire_read_uint128(wire, sizeof wire, stored), BTSIG_OK);
    assert_memory_equal(stored, wire, sizeof wire);
    btsig_test_assert_error(btsig_wire_write_uint128(out, sizeof out, stored), BTSIG_OK);
    assert_memory_equal(out, wire, sizeof wire);
    btsig_test_assert_error(btsig_wire_read_uint128(wire, 15, stored), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_wire_write_uint128(NULL, sizeof out, stored), BTSIG_INVALID_ARGUMENT);
}

static void test_signed_magnitude32_round_trip(void** state) {
    const uint8_t negative_one[] = {0x01, 0x00, 0x00, 0x80};
    const uint8_t unconfigured[] = {0x00, 0x00, 0x00, 0x80};
    uint8_t out[4];
    int64_t raw = 0;
    (void)state;
    btsig_test_assert_error(btsig_wire_read(negative_one, sizeof negative_one, BTSIG_WIRE_SIGNED_MAGNITUDE32, &raw),
                            BTSIG_OK);
    assert_int_equal(raw, -1);
    btsig_test_assert_error(btsig_wire_write_signed_magnitude32(out, sizeof out, raw), BTSIG_OK);
    assert_memory_equal(out, negative_one, sizeof negative_one);
    btsig_test_assert_error(btsig_wire_read(unconfigured, sizeof unconfigured, BTSIG_WIRE_SIGNED_MAGNITUDE32, &raw),
                            BTSIG_OK);
    assert_true(raw == (int64_t)0x80000000LL);
    btsig_test_assert_error(btsig_wire_write_signed_magnitude32(out, sizeof out, raw), BTSIG_OUT_OF_RANGE);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_type_properties),
        cmocka_unit_test(test_read_little_endian_and_sign),
        cmocka_unit_test(test_read_failures_and_write),
        cmocka_unit_test(test_uint128_round_trip),
        cmocka_unit_test(test_signed_magnitude32_round_trip),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
