#include "internal.h"
#include "test_support.h"

static void prepare_descriptor(btsig_characteristic_descriptor* descriptor, btsig_field_row* row) {
    *row = (btsig_field_row){
        .member_kind = BTSIG_VALUE_UINT8,
        .wire_type = BTSIG_WIRE_UINT8,
    };
    btsig_test_init_descriptor(descriptor, row, 1, sizeof(uint8_t));
}

static void test_decodes_scalar(void** state) {
    const uint8_t wire[] = {42};
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    MeasuredWire measured = {.fixed_octets = 1};
    uint8_t output = 0;
    (void)state;
    prepare_descriptor(&descriptor, &row);
    btsig_test_assert_error(codec_decode_fields(&descriptor, (btsig_bytes){wire, 1}, &measured, &output), BTSIG_OK);
    assert_int_equal(output, 42);
}

static void test_validation_preserves_output(void** state) {
    const uint8_t wire[] = {9};
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_RANGE(10, 20)};
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    MeasuredWire measured = {.fixed_octets = 1};
    uint8_t output = 99;
    (void)state;
    prepare_descriptor(&descriptor, &row);
    row.concerns = BTSIG_CONCERN_RANGE;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    btsig_test_assert_error(codec_decode_fields(&descriptor, (btsig_bytes){wire, 1}, &measured, NULL),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(output, 99);
    btsig_test_assert_error(codec_decode_fields(&descriptor, (btsig_bytes){wire, 0}, &measured, &output),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(output, 99);
}

static void test_closed_zero_domain_is_not_rfu_on_receive(void** state) {
    const uint8_t wire[] = {1};
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_RANGE(0, 0)};
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    MeasuredWire measured = {.fixed_octets = 1};
    uint8_t output = 0;
    (void)state;
    prepare_descriptor(&descriptor, &row);
    row.concerns = BTSIG_CONCERN_RANGE;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    btsig_test_assert_error(codec_decode_fields(&descriptor, (btsig_bytes){wire, 1}, &measured, &output),
                            BTSIG_OUT_OF_RANGE);
}

static void test_schema_rfu_word_is_ignored_on_receive(void** state) {
    const uint8_t wire[] = {1};
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_RANGE(0, 0)};
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    MeasuredWire measured = {.fixed_octets = 1};
    uint8_t output = 0;
    (void)state;
    prepare_descriptor(&descriptor, &row);
    row.concerns = BTSIG_CONCERN_RANGE;
    row.rfu = 1;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    btsig_test_assert_error(codec_decode_fields(&descriptor, (btsig_bytes){wire, 1}, &measured, &output), BTSIG_OK);
    assert_int_equal(output, 1);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_decodes_scalar),
        cmocka_unit_test(test_validation_preserves_output),
        cmocka_unit_test(test_closed_zero_domain_is_not_rfu_on_receive),
        cmocka_unit_test(test_schema_rfu_word_is_ignored_on_receive),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
