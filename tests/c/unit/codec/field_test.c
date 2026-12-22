#include "btsig/schema/concern.h"
#include "btsig/schema/field.h"

#include "internal.h"
#include "test_support.h"

static void test_concern_sizes_and_domains(void** state) {
    int64_t minimum = 1;
    int64_t maximum = 2;
    (void)state;
    assert_int_equal(codec_concern_octets(0), 16);
    assert_int_equal(codec_concern_octets(BTSIG_CONCERN_COUNT - 1), 2);
    assert_int_equal(codec_concern_octets(BTSIG_CONCERN_COUNT), 0);
    assert_true(codec_wire_domain(BTSIG_WIRE_SINT8, 0, &minimum, &maximum));
    assert_int_equal(minimum, -128);
    assert_int_equal(maximum, 127);
    assert_true(codec_wire_domain(BTSIG_WIRE_UINT16, 5, &minimum, &maximum));
    assert_int_equal(minimum, 0);
    assert_int_equal(maximum, 31);
    assert_false(codec_wire_domain(0xff, 0, &minimum, &maximum));
}

static void test_loads_concerns(void** state) {
    static const uint8_t concern_data[] = {
        BTSIG_CONCERN_DATA_RANGE(-2, 9),
        BTSIG_CONCERN_DATA_SCALE(3, -1, 0),
        BTSIG_CONCERN_DATA_SLICE(2, 4),
    };
    btsig_field_row row = {
        .member_kind = BTSIG_VALUE_SINT8,
        .wire_type = BTSIG_WIRE_UINT8,
        .concerns = BTSIG_CONCERN_RANGE | BTSIG_CONCERN_SCALE | BTSIG_CONCERN_SLICE,
    };
    btsig_characteristic_descriptor descriptor = {0};
    btsig_field_descriptor field;
    (void)state;
    btsig_test_init_descriptor(&descriptor, &row, 1, 1);
    descriptor.tables.concern_data = concern_data;
    descriptor.layout.concern_data_size = sizeof concern_data;
    assert_true(codec_field_load(&descriptor, 0, &field));
    assert_int_equal(field.limits.raw_minimum, -2);
    assert_int_equal(field.limits.raw_maximum, 9);
    assert_int_equal(field.scale.coefficient, 3);
    assert_int_equal(field.wire.bit_offset, 2);
    assert_int_equal(field.wire.bit_width, 4);
    assert_int_equal(field.rfu, 0);
    row.rfu = 1;
    assert_true(codec_field_load(&descriptor, 0, &field));
    assert_int_equal(field.rfu, 1);
}

static void test_rejects_malformed_rows(void** state) {
    btsig_field_row row = {.wire_type = BTSIG_WIRE_UINT8};
    btsig_characteristic_descriptor descriptor = {0};
    btsig_field_descriptor field;
    (void)state;
    btsig_test_init_descriptor(&descriptor, &row, 1, 1);
    assert_false(codec_field_load(&descriptor, 1, &field));
    row.concerns = (uint16_t)(1U << BTSIG_CONCERN_COUNT);
    assert_false(codec_field_load(&descriptor, 0, &field));
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_concern_sizes_and_domains),
        cmocka_unit_test(test_loads_concerns),
        cmocka_unit_test(test_rejects_malformed_rows),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
