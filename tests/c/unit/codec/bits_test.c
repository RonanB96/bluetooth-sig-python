#include "btsig/schema/concern.h"

#include "internal.h"
#include "test_support.h"

static void test_separates_reserved_bits(void** state) {
    btsig_field_descriptor field = {0};
    int64_t stored = 0;
    (void)state;
    field.limits.flag_mask = 0x81;
    assert_int_equal(codec_separate_reserved(0x89, &field, 0x08, &stored), BTSIG_OK);
    assert_int_equal(stored, 0x81);
    assert_int_equal(codec_separate_reserved(0x82, &field, 0x08, &stored), BTSIG_OUT_OF_RANGE);
    assert_int_equal(codec_separate_reserved(-1, &field, 0, &stored), BTSIG_OUT_OF_RANGE);
}

static void test_validates_slice_placement(void** state) {
    static const uint8_t concerns[] = {
        BTSIG_CONCERN_DATA_FLAGS_MASK(0xFF),
        BTSIG_CONCERN_DATA_SLICE(0, 4),
    };
    btsig_field_row rows[] = {
        {
            .member_kind = BTSIG_VALUE_UINT8,
            .wire_type = BTSIG_WIRE_UINT8,
            .concerns = BTSIG_CONCERN_FLAGS_MASK,
        },
        {
            .member_kind = BTSIG_VALUE_UINT8,
            .member_offset = 1,
            .wire_type = BTSIG_WIRE_UINT8,
            .concern_data_offset = 8,
            .concerns = BTSIG_CONCERN_SLICE,
        },
    };
    btsig_characteristic_descriptor descriptor = {0};
    uint64_t occupied = 0;
    (void)state;
    btsig_test_init_descriptor(&descriptor, rows, 2, 2);
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    assert_int_equal(codec_reserved_mask(&descriptor, 0), 0x0F);
    assert_true(codec_slice_valid(&descriptor, 1, &occupied));
    assert_false(codec_slice_valid(&descriptor, 1, &occupied));
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_separates_reserved_bits),
        cmocka_unit_test(test_validates_slice_placement),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
