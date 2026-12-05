#include "btsig/wire/decimal.h"

#include "test_support.h"

static void test_decades(void** state) {
    (void)state;
    assert_float_equal(btsig_wire_decade(0), 1.0, 0.0);
    assert_float_equal(btsig_wire_decade(3), 1000.0, 0.0);
    assert_float_equal(btsig_wire_decade(18), 1e18, 1e6);
}

int main(void) {
    const struct CMUnitTest tests[] = {cmocka_unit_test(test_decades)};
    return cmocka_run_group_tests(tests, NULL, NULL);
}
