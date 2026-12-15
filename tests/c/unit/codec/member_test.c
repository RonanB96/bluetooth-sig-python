#include "internal.h"
#include "test_support.h"

static void test_fit_and_array_offset(void** state) {
    btsig_field_descriptor field = {0};
    (void)state;
    btsig_test_init_field(&field, BTSIG_VALUE_UINT16, BTSIG_WIRE_UINT16, 2);
    assert_true(codec_member_fits(&field, 4));
    assert_false(codec_member_fits(&field, 3));
    field.wire.array_capacity = 4;
    assert_int_equal(codec_array_data_offset(&field), sizeof(uint16_t));
    assert_true(codec_member_fits(&field, 12));
    assert_false(codec_member_fits(&field, 11));
    field.member.kind = BTSIG_VALUE_UTF8;
    field.wire.array_capacity = 0;
    field.wire.type = BTSIG_WIRE_UTF8;
    field.wire.utf8_capacity = 1;
    assert_true(codec_member_fits(&field, 6));
    assert_false(codec_member_fits(&field, 5));
    btsig_test_init_field(&field, BTSIG_VALUE_UINT128, BTSIG_WIRE_UINT128, 0);
    field.wire.array_capacity = 2;
    assert_int_equal(codec_array_data_offset(&field), sizeof(uint16_t));
    assert_true(codec_member_fits(&field, 34));
    assert_false(codec_member_fits(&field, 33));
}

static void test_store_and_load_boundaries(void** state) {
    uint8_t memory[8] = {0};
    const uint8_t expected[8] = {0, 0x34, 0x12, 0, 0, 0, 0, 0};
    btsig_field_descriptor field = {0};
    int64_t raw = 0;
    (void)state;
    btsig_test_init_field(&field, BTSIG_VALUE_UINT16, BTSIG_WIRE_UINT16, 1);
    assert_true(codec_member_storable(&field));
    assert_true(codec_store_member(memory, &field, 0x1234));
    assert_memory_equal(memory, expected, sizeof memory);
    btsig_test_assert_error(codec_load_integer(memory + 1, BTSIG_VALUE_UINT16, &raw), BTSIG_OK);
    assert_int_equal(raw, 0x1234);
    btsig_test_assert_error(codec_load_integer(memory, BTSIG_VALUE_UUID, &raw), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_fit_and_array_offset),
        cmocka_unit_test(test_store_and_load_boundaries),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
