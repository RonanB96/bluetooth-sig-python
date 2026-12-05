#include "btsig/schema/field.h"
#include "btsig/wire/subbyte.h"

#include "test_support.h"

static void test_width_tags(void** state) {
    (void)state;
    assert_int_equal(btsig_wire_bit_width(BTSIG_WIRE_UINT1), 1);
    assert_int_equal(btsig_wire_bit_width(BTSIG_WIRE_UINT5), 5);
    assert_int_equal(btsig_wire_bit_width(BTSIG_WIRE_PACKED_UINT(7)), 7);
    assert_int_equal(btsig_wire_bit_width(BTSIG_WIRE_UINT8), 0);
}

static void test_read_and_write_preserve_other_bits(void** state) {
    uint8_t bytes[] = {0x55, 0xF1};
    const uint8_t expected[] = {0xAD, 0xF0};
    int64_t raw = 0;
    (void)state;
    btsig_test_assert_error(btsig_wire_read_bits(bytes, sizeof bytes, 3, 6, &raw), BTSIG_OK);
    assert_int_equal(raw, 42);
    btsig_test_assert_error(btsig_wire_write_bits(bytes, sizeof bytes, 3, 6, 21), BTSIG_OK);
    assert_memory_equal(bytes, expected, sizeof bytes);
}

static void test_invalid_ranges(void** state) {
    uint8_t byte = 0;
    int64_t raw = 0;
    (void)state;
    btsig_test_assert_error(btsig_wire_read_bits(NULL, 1, 0, 1, &raw), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_wire_read_bits(&byte, 1, 7, 2, &raw), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_wire_write_bits(&byte, 1, 0, 7, 128), BTSIG_OUT_OF_RANGE);
    btsig_test_assert_error(btsig_wire_write_bits(&byte, 1, 0, 0, 0), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_width_tags),
        cmocka_unit_test(test_read_and_write_preserve_other_bits),
        cmocka_unit_test(test_invalid_ranges),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
