#include "btsig/codec/codec.h"

#include "codec_fakes.h"
#include "test_support.h"

static void prepare_descriptor(btsig_characteristic_descriptor* descriptor, btsig_field_row* row) {
    *row = (btsig_field_row){
        .member_kind = BTSIG_VALUE_UINT8,
        .wire_type = BTSIG_WIRE_UINT8,
    };
    btsig_test_init_descriptor(descriptor, row, 1, sizeof(uint8_t));
}

static void test_decode_validates_before_mutation(void** state) {
    const uint8_t wire[] = {42};
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    uint8_t value = 99;
    (void)state;
    codec_fakes_reset();
    prepare_descriptor(&descriptor, &row);
    btsig_test_assert_error(btsig_codec_decode(&descriptor, (btsig_bytes){wire, 1}, NULL, &value, sizeof value),
                            BTSIG_OK);
    assert_int_equal(value, 42);
    assert_int_equal(codec_fakes_decode_calls(), 2);
    value = 99;
    btsig_test_assert_error(btsig_codec_decode(&descriptor, (btsig_bytes){wire, 0}, NULL, &value, sizeof value),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(value, 99);
    codec_fakes_set_decode_status(BTSIG_NOT_KNOWN);
    btsig_test_assert_error(btsig_codec_decode(&descriptor, (btsig_bytes){wire, 1}, NULL, &value, sizeof value),
                            BTSIG_NOT_KNOWN);
    assert_int_equal(value, 99);
}

static void test_encode_preserves_written_on_failure(void** state) {
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    uint8_t value = 42;
    uint8_t output = 0;
    size_t written = 77;
    (void)state;
    codec_fakes_reset();
    codec_fakes_set_queued_byte(42);
    prepare_descriptor(&descriptor, &row);
    btsig_test_assert_error(btsig_codec_encode(&descriptor, BTSIG_OK, &value, sizeof value, &output, 1, &written),
                            BTSIG_OK);
    assert_int_equal(output, 42);
    assert_int_equal(written, 1);
    assert_int_equal(codec_fakes_nonwriting_encodes(), 1);
    written = 77;
    btsig_test_assert_error(btsig_codec_encode(&descriptor, BTSIG_OK, &value, sizeof value, &output, 0, &written),
                            BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(written, 77);
}

static void test_invalid_arguments_and_destination_sizes(void** state) {
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    uint8_t value = 0;
    (void)state;
    prepare_descriptor(&descriptor, &row);
    btsig_test_assert_error(btsig_codec_decode(&descriptor, (btsig_bytes){NULL, 1}, NULL, &value, sizeof value),
                            BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_codec_decode(&descriptor, (btsig_bytes){NULL, 0}, NULL, &value, 0),
                            BTSIG_BUFFER_TOO_SMALL);
    btsig_test_assert_error(btsig_codec_encode(&descriptor, BTSIG_OK, &value, sizeof value, NULL, 0, NULL),
                            BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_decode_validates_before_mutation),
        cmocka_unit_test(test_encode_preserves_written_on_failure),
        cmocka_unit_test(test_invalid_arguments_and_destination_sizes),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
