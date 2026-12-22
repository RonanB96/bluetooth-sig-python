#include "internal.h"
#include "test_support.h"

static void test_table_refs_and_sentinels(void** state) {
    static const char text[] = "abc";
    static const btsig_sentinel sentinels[] = {{255, BTSIG_SENTINEL_NOT_KNOWN}};
    static const int64_t allowed[] = {4, 5};
    btsig_characteristic_descriptor descriptor = {0};
    btsig_field_descriptor field = {0};
    (void)state;
    descriptor.tables.text = text;
    descriptor.tables.sentinels = sentinels;
    descriptor.tables.allowed = allowed;
    field.text.name_offset = 1;
    field.limits.sentinels.count = 1;
    field.limits.allowed.count = 2;
    const FieldRefs refs = codec_field_refs(&descriptor, &field);
    assert_string_equal(refs.name, "bc");
    assert_ptr_equal(refs.sentinels, sentinels);
    assert_ptr_equal(refs.allowed, allowed);
    assert_ptr_equal(codec_find_sentinel(sentinels, 1, 255), sentinels);
    assert_null(codec_find_sentinel(NULL, 1, 255));
    assert_ptr_equal(codec_find_sentinel_by_meaning(sentinels, 1, BTSIG_SENTINEL_NOT_KNOWN), sentinels);
    assert_null(codec_find_sentinel_by_meaning(sentinels, 1, BTSIG_SENTINEL_NOT_VALID));
    assert_int_equal(codec_sentinel_status(BTSIG_SENTINEL_NOT_KNOWN), BTSIG_NOT_KNOWN);
    assert_int_equal(codec_sentinel_status(BTSIG_SENTINEL_NOT_VALID), BTSIG_NOT_VALID);
    assert_int_equal(codec_sentinel_status(BTSIG_SENTINEL_NOT_CONFIGURED), BTSIG_NOT_CONFIGURED);
    assert_int_equal(codec_sentinel_status(BTSIG_SENTINEL_OR_GREATER), BTSIG_OR_GREATER);
    assert_int_equal(codec_sentinel_status((btsig_sentinel_meaning)99), BTSIG_INVALID_ARGUMENT);
    assert_true(codec_is_sentinel_status(BTSIG_NOT_KNOWN));
    assert_true(codec_is_sentinel_status(BTSIG_NOT_CONFIGURED));
    assert_true(codec_is_sentinel_status(BTSIG_OR_GREATER));
    assert_true(codec_is_sentinel_status(BTSIG_NOT_AVAILABLE));
    assert_false(codec_is_sentinel_status(BTSIG_OK));
    assert_false(codec_is_sentinel_status(BTSIG_OUT_OF_RANGE));
    btsig_sentinel_meaning meaning = BTSIG_SENTINEL_NOT_VALID;
    assert_true(codec_status_to_sentinel_meaning(BTSIG_NOT_KNOWN, &meaning));
    assert_int_equal(meaning, BTSIG_SENTINEL_NOT_KNOWN);
    assert_true(codec_status_to_sentinel_meaning(BTSIG_OR_GREATER, &meaning));
    assert_int_equal(meaning, BTSIG_SENTINEL_OR_GREATER);
    assert_false(codec_status_to_sentinel_meaning(BTSIG_OK, &meaning));
}

static void test_value_acceptance(void** state) {
    const int64_t allowed[] = {2, 4};
    btsig_field_descriptor field = {0};
    (void)state;
    field.limits.raw_minimum = 1;
    field.limits.raw_maximum = 5;
    assert_true(codec_value_accepted(3, &field, NULL));
    assert_false(codec_value_accepted(0, &field, NULL));
    field.limits.allowed.count = 2;
    assert_true(codec_value_accepted(4, &field, allowed));
    assert_false(codec_value_accepted(3, &field, allowed));
    assert_false(codec_value_accepted(4, &field, NULL));
    field.limits.allowed.count = 0;
    field.limits.flag_mask = 0x05;
    assert_true(codec_value_accepted(4, &field, NULL));
    assert_false(codec_value_accepted(2, &field, NULL));
}

static void test_presence_polarity(void** state) {
    (void)state;
    assert_true(codec_present(BTSIG_PRESENT_ALWAYS, 0));
    assert_true(codec_present(BTSIG_PRESENT_IF_SET(2), 4));
    assert_false(codec_present(BTSIG_PRESENT_IF_SET(2), 0));
    assert_true(codec_present(BTSIG_PRESENT_IF_CLEAR(2), 0));
    assert_false(codec_present(BTSIG_PRESENT_IF_CLEAR(2), 4));
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_table_refs_and_sentinels),
        cmocka_unit_test(test_value_acceptance),
        cmocka_unit_test(test_presence_polarity),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
