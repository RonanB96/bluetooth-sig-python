#include "internal.h"
#include "test_support.h"

static void prepare_descriptor(btsig_characteristic_descriptor* descriptor, btsig_field_row* row) {
    *row = (btsig_field_row){
        .member_kind = BTSIG_VALUE_UINT8,
        .wire_type = BTSIG_WIRE_UINT8,
    };
    btsig_test_init_descriptor(descriptor, row, 1, sizeof(uint8_t));
}

static void test_encodes_scalar(void** state) {
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    MeasuredWire measured = {.fixed_octets = 1};
    uint8_t value = 42;
    uint8_t output = 0;
    CodecSink sink = {&output, 1, true};
    size_t produced = 0;
    (void)state;
    prepare_descriptor(&descriptor, &row);
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_OK, &value, &sink, &measured, &produced), BTSIG_OK);
    assert_int_equal(output, 42);
    assert_int_equal(produced, 1);
}

static void test_encode_rejects_range_and_small_buffer(void** state) {
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_RANGE(0, 10)};
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    MeasuredWire measured = {.fixed_octets = 1};
    uint8_t value = 11;
    uint8_t output = 99;
    size_t produced = 7;
    (void)state;
    prepare_descriptor(&descriptor, &row);
    row.concerns = BTSIG_CONCERN_RANGE;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    CodecSink sink = {&output, 1, true};
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_OK, &value, &sink, &measured, &produced),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(output, 99);
    assert_int_equal(produced, 7);
    value = 9;
    sink.size = 0;
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_OK, &value, &sink, &measured, &produced),
                            BTSIG_BUFFER_TOO_SMALL);
}

static void prepare_sentinel_descriptor(btsig_characteristic_descriptor* descriptor, btsig_field_row* row,
                                        const btsig_sentinel* sentinels, const uint8_t* concerns, size_t concern_size) {
    prepare_descriptor(descriptor, row);
    row->concerns = BTSIG_CONCERN_SENTINELS;
    descriptor->tables.sentinels = sentinels;
    descriptor->tables.concern_data = concerns;
    descriptor->layout.concern_data_size = (uint16_t)concern_size;
}

static void test_encode_writes_declared_sentinel_status(void** state) {
    static const btsig_sentinel sentinels[] = {{255, BTSIG_SENTINEL_NOT_KNOWN}};
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_SENTINELS(0, 1)};
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    MeasuredWire measured = {.fixed_octets = 1};
    uint8_t output = 0;
    CodecSink sink = {&output, 1, true};
    size_t produced = 0;
    (void)state;
    prepare_sentinel_descriptor(&descriptor, &row, sentinels, concerns, sizeof concerns);
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_NOT_KNOWN, NULL, &sink, &measured, &produced),
                            BTSIG_OK);
    assert_int_equal(output, 255);
    assert_int_equal(produced, 1);
}

static void test_encode_rejects_undeclared_status_and_sentinel_measurement(void** state) {
    static const btsig_sentinel sentinels[] = {{255, BTSIG_SENTINEL_NOT_KNOWN}};
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_SENTINELS(0, 1)};
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    MeasuredWire measured = {.fixed_octets = 1};
    uint8_t value = 255;
    uint8_t output = 99;
    CodecSink sink = {&output, 1, true};
    size_t produced = 7;
    (void)state;
    prepare_sentinel_descriptor(&descriptor, &row, sentinels, concerns, sizeof concerns);
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_NOT_VALID, &value, &sink, &measured, &produced),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(output, 99);
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_OK, &value, &sink, &measured, &produced),
                            BTSIG_OUT_OF_RANGE);
    prepare_descriptor(&descriptor, &row);
    value = 9;
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_NOT_KNOWN, &value, &sink, &measured, &produced),
                            BTSIG_OUT_OF_RANGE);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_encodes_scalar),
        cmocka_unit_test(test_encode_rejects_range_and_small_buffer),
        cmocka_unit_test(test_encode_writes_declared_sentinel_status),
        cmocka_unit_test(test_encode_rejects_undeclared_status_and_sentinel_measurement),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
