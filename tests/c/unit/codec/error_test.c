#include "internal.h"
#include "test_support.h"

static void test_result_construction_and_annotation(void** state) {
    const uint8_t bytes[] = {1, 2};
    const btsig_bytes span = {bytes, sizeof bytes};
    const btsig_error error = codec_make_error(BTSIG_OUT_OF_RANGE, "field", span);
    btsig_error annotated = error;
    (void)state;

    assert_int_equal(error.status, BTSIG_OUT_OF_RANGE);
    assert_string_equal(error.field, "field");
    assert_ptr_equal(error.bytes.data, bytes);
    annotated.characteristic = (const btsig_characteristic*)(uintptr_t)1;
    annotated = codec_annotate(annotated, "other", (btsig_bytes){0});
    assert_null(annotated.characteristic);
    assert_string_equal(annotated.field, "other");
    assert_null(annotated.bytes.data);
}

static void test_accept_carries_span(void** state) {
    const uint8_t bytes[] = {7};
    const btsig_error accepted = codec_accept((btsig_bytes){bytes, 1});
    (void)state;
    assert_int_equal(accepted.status, BTSIG_OK);
    assert_null(accepted.field);
    assert_ptr_equal(accepted.bytes.data, bytes);
    assert_int_equal(accepted.bytes.size, 1);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_result_construction_and_annotation),
        cmocka_unit_test(test_accept_carries_span),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
