#include "btsig/schema/concern.h"

#include "internal.h"
#include "test_support.h"

static void test_measures_fixed_layout(void** state) {
    btsig_field_row rows[] = {
        {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_UINT8},
        {.member_kind = BTSIG_VALUE_UINT16, .member_offset = 2, .wire_type = BTSIG_WIRE_UINT16},
    };
    btsig_characteristic_descriptor descriptor = {0};
    MeasuredWire measured;
    (void)state;
    btsig_test_init_descriptor(&descriptor, rows, 2, 4);
    btsig_test_assert_error(codec_measure_wire(&descriptor, NULL, &measured), BTSIG_OK);
    assert_int_equal(measured.fixed_octets, 3);
    assert_false(measured.optional);
}

static void test_measures_packed_layout(void** state) {
    btsig_field_row rows[] = {
        {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_PACKED_UINT(3)},
        {.member_kind = BTSIG_VALUE_UINT8, .member_offset = 1, .wire_type = BTSIG_WIRE_UINT5},
    };
    btsig_characteristic_descriptor descriptor = {0};
    MeasuredWire measured;
    (void)state;
    btsig_test_init_descriptor(&descriptor, rows, 2, 2);
    btsig_test_assert_error(codec_measure_wire(&descriptor, NULL, &measured), BTSIG_OK);
    assert_true(measured.bit_packed);
    assert_int_equal(measured.fixed_octets, 1);
}

static void test_fixed_array_precedes_another_field(void** state) {
    btsig_field_row rows[] = {
        {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_UINT8, .concerns = BTSIG_CONCERN_ARRAY},
        {.member_kind = BTSIG_VALUE_UINT8, .member_offset = 4, .wire_type = BTSIG_WIRE_UINT8},
    };
    static const uint8_t fixed[] = {BTSIG_CONCERN_DATA_ARRAY(2, 2, 0)};
    static const uint8_t variable[] = {BTSIG_CONCERN_DATA_ARRAY(0, 4, 0)};
    btsig_characteristic_descriptor descriptor = {0};
    MeasuredWire measured;
    (void)state;
    btsig_test_init_descriptor(&descriptor, rows, 2, 5);
    descriptor.tables.concern_data = fixed;
    descriptor.layout.concern_data_size = sizeof fixed;
    btsig_test_assert_error(codec_measure_wire(&descriptor, NULL, &measured), BTSIG_OK);
    assert_int_equal(measured.fixed_octets, 3);
    assert_false(measured.arrays);
    descriptor.tables.concern_data = variable;
    descriptor.layout.concern_data_size = sizeof variable;
    btsig_test_assert_error(codec_measure_wire(&descriptor, NULL, &measured), BTSIG_INVALID_ARGUMENT);
}

static void test_uint48_array_layout_uses_uint64_members(void** state) {
    btsig_field_row row = {
        .member_kind = BTSIG_VALUE_UINT64, .wire_type = BTSIG_WIRE_UINT48, .concerns = BTSIG_CONCERN_ARRAY};
    static const uint8_t addresses[] = {BTSIG_CONCERN_DATA_ARRAY(1, 42, 0)};
    btsig_characteristic_descriptor descriptor = {0};
    MeasuredWire measured;
    (void)state;
    btsig_test_init_descriptor(&descriptor, &row, 1, 344);
    descriptor.tables.concern_data = addresses;
    descriptor.layout.concern_data_size = sizeof addresses;
    btsig_test_assert_error(codec_measure_wire(&descriptor, NULL, &measured), BTSIG_OK);
    assert_true(measured.arrays);
}

static void test_rejects_malformed_tail_and_missing_tables(void** state) {
    btsig_field_row row = {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_UINT8};
    btsig_characteristic_descriptor descriptor = {0};
    MeasuredWire measured;
    (void)state;
    btsig_test_init_descriptor(&descriptor, &row, 1, 1);
    descriptor.tables.fields = NULL;
    btsig_test_assert_error(codec_measure_wire(&descriptor, NULL, &measured), BTSIG_INVALID_ARGUMENT);
    descriptor.tables.fields = &row;
    row.wire_type = BTSIG_WIRE_UTF8;
    row.member_kind = BTSIG_VALUE_UTF8;
    row.concerns = BTSIG_CONCERN_UTF8;
    static const uint8_t zero_capacity[] = {BTSIG_CONCERN_DATA_UTF8(0)};
    descriptor.tables.concern_data = zero_capacity;
    descriptor.layout.concern_data_size = sizeof zero_capacity;
    btsig_test_assert_error(codec_measure_wire(&descriptor, NULL, &measured), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_measures_fixed_layout),
        cmocka_unit_test(test_measures_packed_layout),
        cmocka_unit_test(test_fixed_array_precedes_another_field),
        cmocka_unit_test(test_uint48_array_layout_uses_uint64_members),
        cmocka_unit_test(test_rejects_malformed_tail_and_missing_tables),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
