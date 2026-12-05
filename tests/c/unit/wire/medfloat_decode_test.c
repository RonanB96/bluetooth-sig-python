#include <math.h>

#include "medfloat.h"
#include "medfloat_internal.h"
#include "test_support.h"

static void test_ordinary_and_special_values(void** state) {
    double value = 0.0;
    (void)state;
    btsig_test_assert_error(btsig_wire_decode_medfloat16(123, &value), BTSIG_OK);
    assert_float_equal(value, 123.0, 0.0);
    btsig_test_assert_error(btsig_wire_decode_medfloat16(btsig_medfloat16_format.positive_infinity, &value), BTSIG_OK);
    assert_true(isinf(value) && value > 0.0);
    btsig_test_assert_error(btsig_wire_decode_medfloat16(btsig_medfloat16_format.nan, &value), BTSIG_OK);
    assert_true(isnan(value));
    btsig_test_assert_error(btsig_wire_decode_medfloat16(btsig_medfloat16_format.nres, &value), BTSIG_OUT_OF_RANGE);
}

static void test_null_output(void** state) {
    (void)state;
    btsig_test_assert_error(btsig_wire_decode_medfloat16(0, NULL), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_wire_decode_medfloat32(0, NULL), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_ordinary_and_special_values),
        cmocka_unit_test(test_null_output),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
