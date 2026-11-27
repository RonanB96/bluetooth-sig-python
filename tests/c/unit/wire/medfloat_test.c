#include <math.h>

#include "medfloat_internal.h"
#include "test_support.h"

static void test_formats_and_products(void** state) {
    (void)state;
    assert_int_equal(btsig_medfloat16_format.mantissa.maximum, 2047);
    assert_int_equal(btsig_medfloat32_format.exponent.minimum, -128);
    assert_float_equal(medfloat_decade_power(0), 1.0, 0.0);
    assert_float_equal(medfloat_decade_power(-3), 0.001, 1e-12);
    assert_float_equal(medfloat_product(123, 2), 12300.0, 0.0);
}

int main(void) {
    const struct CMUnitTest tests[] = {cmocka_unit_test(test_formats_and_products)};
    return cmocka_run_group_tests(tests, NULL, NULL);
}
