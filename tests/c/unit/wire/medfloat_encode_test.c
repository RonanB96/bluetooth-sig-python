#include <math.h>

#include "medfloat.h"
#include "medfloat_internal.h"
#include "test_support.h"

static void test_round_and_special_values(void** state) {
    int64_t raw = -1;
    (void)state;
    btsig_test_assert_error(btsig_wire_encode_medfloat16(123.0, &raw), BTSIG_OK);
    assert_int_equal(raw, 0xF4CE);
    btsig_test_assert_error(btsig_wire_encode_medfloat16(NAN, &raw), BTSIG_OK);
    assert_int_equal(raw, btsig_medfloat16_format.nan);
    btsig_test_assert_error(btsig_wire_encode_medfloat16(-INFINITY, &raw), BTSIG_OK);
    assert_int_equal(raw, btsig_medfloat16_format.negative_infinity);
}

static void test_out_of_range_and_null(void** state) {
    int64_t raw = 42;
    (void)state;
    btsig_test_assert_error(btsig_wire_encode_medfloat16(1e300, &raw), BTSIG_OUT_OF_RANGE);
    assert_int_equal(raw, 42);
    btsig_test_assert_error(btsig_wire_encode_medfloat32(0.0, NULL), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_round_and_special_values),
        cmocka_unit_test(test_out_of_range_and_null),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
