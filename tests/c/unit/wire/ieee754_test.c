#include "ieee754.h"
#include "test_support.h"

static void test_decode_known_bits(void** state) {
    double value = 0.0;
    (void)state;
    btsig_test_assert_error(btsig_wire_decode_binary32(INT64_C(0x3FC00000), &value), BTSIG_OK);
    assert_float_equal(value, 1.5, 0.0);
    btsig_test_assert_error(btsig_wire_decode_binary32(0, NULL), BTSIG_INVALID_ARGUMENT);
}

static void test_encode_known_bits(void** state) {
    int64_t raw = 0;
    (void)state;
    btsig_test_assert_error(btsig_wire_encode_binary32(1.5, &raw), BTSIG_OK);
    assert_int_equal(raw, INT64_C(0x3FC00000));
    btsig_test_assert_error(btsig_wire_encode_binary32(1.5, NULL), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_decode_known_bits),
        cmocka_unit_test(test_encode_known_bits),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
