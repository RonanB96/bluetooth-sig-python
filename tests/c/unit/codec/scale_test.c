#include <math.h>

#include "internal.h"
#include "test_support.h"

static void test_scale_composition(void** state) {
    btsig_field_descriptor field = {0};
    int64_t raw = 0;
    (void)state;
    field.scale = (btsig_scale_spec){2, -1, 2};
    assert_float_equal(codec_scale_raw(5, &field), 4.0, 0.0);
    btsig_test_assert_error(codec_raw_from_scaled(4.0, &field, &raw), BTSIG_OK);
    assert_int_equal(raw, 5);
    btsig_test_assert_error(codec_raw_from_scaled(4.4, &field, &raw), BTSIG_OK);
    assert_int_equal(raw, 6);
}

static void test_scale_failures_preserve_output(void** state) {
    btsig_field_descriptor field = {0};
    int64_t raw = 19;
    (void)state;
    field.scale = (btsig_scale_spec){1, 0, 0};
    btsig_test_assert_error(codec_raw_from_scaled(NAN, &field, &raw), BTSIG_INVALID_ARGUMENT);
    assert_int_equal(raw, 19);
    btsig_test_assert_error(codec_raw_from_scaled(1.0, &field, &raw), BTSIG_OK);
    field.scale.coefficient = 0;
    btsig_test_assert_error(codec_raw_from_scaled(1.0, &field, &raw), BTSIG_INVALID_ARGUMENT);
    assert_int_equal(raw, 1);
    field.scale.coefficient = 1;
    btsig_test_assert_error(codec_raw_from_scaled((double)INT64_MAX, &field, &raw), BTSIG_OUT_OF_RANGE);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_scale_composition),
        cmocka_unit_test(test_scale_failures_preserve_output),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
