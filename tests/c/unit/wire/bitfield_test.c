#include "btsig/wire/bitfield.h"

#include "test_support.h"

static void test_masks_and_extract(void** state) {
    (void)state;
    assert_int_equal(btsig_wire_low_mask(0), 0);
    assert_int_equal(btsig_wire_low_mask(7), 0x7f);
    assert_int_equal(btsig_wire_low_mask(64), UINT64_MAX);
    assert_int_equal(btsig_wire_extract(0xABCD, 4, 8), 0xBC);
    assert_int_equal(btsig_wire_extract(UINT64_MAX, 64, 1), 0);
}

static void test_signed_conversion(void** state) {
    (void)state;
    assert_int_equal(btsig_wire_sign_extend(0x7F, 8), 127);
    assert_int_equal(btsig_wire_sign_extend(0x80, 8), -128);
    assert_int_equal(btsig_wire_sign_extend(UINT64_MAX, 64), -1);
    assert_int_equal(btsig_wire_sign_extend(0, 0), 0);
    assert_int_equal(btsig_wire_twos_complement(-2, 8), 0xFE);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_masks_and_extract),
        cmocka_unit_test(test_signed_conversion),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
