#include "btsig/schema/field.h"
#include "btsig/wire/word.h"

#include "test_support.h"

static void test_type_properties(void** state) {
    (void)state;
    assert_int_equal(btsig_wire_width(BTSIG_WIRE_SINT24), 3);
    assert_int_equal(btsig_wire_width(BTSIG_WIRE_FLOAT32), 4);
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

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_type_properties),
        cmocka_unit_test(test_read_little_endian_and_sign),
        cmocka_unit_test(test_read_failures_and_write),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
