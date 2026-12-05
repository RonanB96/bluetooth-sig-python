#include "btsig/schema/field.h"

#include <math.h>

#include "real.h"
#include "test_support.h"

static void test_dispatches_reals(void** state) {
    double value = 0.0;
    int64_t raw = 0;
    (void)state;
    btsig_test_assert_error(btsig_wire_decode_real(BTSIG_WIRE_MEDFLOAT16, 123, &value), BTSIG_OK);
    assert_float_equal(value, 123.0, 0.0);
    btsig_test_assert_error(btsig_wire_encode_real(BTSIG_WIRE_FLOAT32, 1.5, &raw), BTSIG_OK);
    assert_int_equal(raw, INT64_C(0x3FC00000));
}

static void test_rejects_unknown_types_and_nulls(void** state) {
    double value = 0.0;
    int64_t raw = 0;
    (void)state;
    btsig_test_assert_error(btsig_wire_decode_real(BTSIG_WIRE_UINT8, 0, &value), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_wire_decode_real(BTSIG_WIRE_FLOAT32, 0, NULL), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_wire_encode_real(BTSIG_WIRE_UINT8, 0.0, &raw), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_wire_encode_real(BTSIG_WIRE_FLOAT32, 0.0, NULL), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_dispatches_reals),
        cmocka_unit_test(test_rejects_unknown_types_and_nulls),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
