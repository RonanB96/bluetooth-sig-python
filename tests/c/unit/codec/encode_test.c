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

static void test_encode_rejects_undeclared_status(void** state) {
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
                            BTSIG_INVALID_ARGUMENT);
    assert_int_equal(output, 99);
    prepare_descriptor(&descriptor, &row);
    value = 9;
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_NOT_KNOWN, &value, &sink, &measured, &produced),
                            BTSIG_INVALID_ARGUMENT);
}

static void test_encode_rejects_own_sentinel_raw_on_measurement_encode(void** state) {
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
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_OK, &value, &sink, &measured, &produced),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(output, 99);
    assert_int_equal(produced, 7);
    produced = 0;
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_NOT_KNOWN, &value, &sink, &measured, &produced),
                            BTSIG_OK);
    assert_int_equal(output, 255);
    assert_int_equal(produced, 1);
}

static void test_encode_stamps_only_matching_sentinel_fields(void** state) {
    static const btsig_sentinel sentinels[] = {{0, BTSIG_SENTINEL_NOT_KNOWN}, {0, BTSIG_SENTINEL_NOT_KNOWN}};
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_SENTINELS(0, 1), BTSIG_CONCERN_DATA_SENTINELS(1, 1)};
    btsig_field_row rows[] = {
        {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_UINT8, .concerns = BTSIG_CONCERN_SENTINELS},
        {.member_kind = BTSIG_VALUE_UINT8,
         .member_offset = 1,
         .concern_data_offset = 4,
         .wire_type = BTSIG_WIRE_UINT8,
         .concerns = BTSIG_CONCERN_SENTINELS},
    };
    btsig_characteristic_descriptor descriptor;
    MeasuredWire measured = {.fixed_octets = 2};
    uint8_t value[] = {0, 15};
    uint8_t output[] = {0, 0};
    CodecSink sink = {output, sizeof output, true};
    size_t produced = 0;
    (void)state;
    btsig_test_init_descriptor(&descriptor, rows, 2, sizeof value);
    descriptor.tables.sentinels = sentinels;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_OK, value, &sink, &measured, &produced), BTSIG_OK);
    assert_int_equal(produced, 2);
    assert_int_equal(output[0], 0);
    assert_int_equal(output[1], 15);
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_NOT_KNOWN, value, &sink, &measured, &produced),
                            BTSIG_OK);
    assert_int_equal(produced, 2);
    assert_int_equal(output[0], 0);
    assert_int_equal(output[1], 15);
    value[0] = 7;
    value[1] = 15;
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_NOT_KNOWN, value, &sink, &measured, &produced),
                            BTSIG_OUT_OF_RANGE);
}

static void test_encode_stamps_unique_meaning_when_value_is_not_sentinel_raw(void** state) {
    static const btsig_sentinel sentinels[] = {{255, BTSIG_SENTINEL_NOT_AVAILABLE}};
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_SENTINELS(0, 1)};
    btsig_field_row rows[] = {
        {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_UINT8},
        {.member_kind = BTSIG_VALUE_UINT8,
         .member_offset = 1,
         .wire_type = BTSIG_WIRE_UINT8,
         .concerns = BTSIG_CONCERN_SENTINELS},
    };
    btsig_characteristic_descriptor descriptor;
    MeasuredWire measured = {.fixed_octets = 2};
    uint8_t value[] = {1, 10};
    uint8_t output[] = {0, 0};
    CodecSink sink = {output, sizeof output, true};
    size_t produced = 0;
    (void)state;
    btsig_test_init_descriptor(&descriptor, rows, 2, sizeof value);
    descriptor.tables.sentinels = sentinels;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_NOT_AVAILABLE, value, &sink, &measured, &produced),
                            BTSIG_OK);
    assert_int_equal(produced, 2);
    assert_int_equal(output[0], 1);
    assert_int_equal(output[1], 255);
}

static void test_sentinel_encode_needs_value_when_any_field_omits_schema_meaning(void** state) {
    static const btsig_sentinel sentinels[] = {{0, BTSIG_SENTINEL_NOT_KNOWN}, {0, BTSIG_SENTINEL_NOT_KNOWN}};
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_SENTINELS(0, 1), BTSIG_CONCERN_DATA_SENTINELS(1, 1)};
    btsig_field_row rows[] = {
        {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_UINT8, .concerns = BTSIG_CONCERN_SENTINELS},
        {.member_kind = BTSIG_VALUE_UINT8, .member_offset = 1, .concern_data_offset = 4, .wire_type = BTSIG_WIRE_UINT8},
    };
    btsig_characteristic_descriptor descriptor;
    (void)state;
    btsig_test_init_descriptor(&descriptor, rows, 2, 2);
    descriptor.tables.sentinels = sentinels;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    assert_true(codec_sentinel_encode_needs_value(&descriptor));
    btsig_test_init_descriptor(&descriptor, rows, 1, 1);
    descriptor.tables.sentinels = sentinels;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    assert_false(codec_sentinel_encode_needs_value(&descriptor));
}

static void test_sentinel_encode_needs_value_for_pure_mixed_and_date_of_birth(void** state) {
    static const btsig_sentinel sentinels[] = {
        {0, BTSIG_SENTINEL_NOT_KNOWN},
        {0, BTSIG_SENTINEL_NOT_KNOWN},
        {0, BTSIG_SENTINEL_NOT_KNOWN},
    };
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_SENTINELS(0, 1), BTSIG_CONCERN_DATA_SENTINELS(1, 1),
                                       BTSIG_CONCERN_DATA_SENTINELS(2, 1)};
    btsig_field_row pure[] = {
        {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_UINT8, .concerns = BTSIG_CONCERN_SENTINELS},
    };
    btsig_field_row mixed[] = {
        {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_UINT8, .concerns = BTSIG_CONCERN_SENTINELS},
        {.member_kind = BTSIG_VALUE_UINT8, .member_offset = 1, .wire_type = BTSIG_WIRE_UINT8},
    };
    btsig_field_row date_of_birth[] = {
        {.member_kind = BTSIG_VALUE_UINT16, .wire_type = BTSIG_WIRE_UINT16, .concerns = BTSIG_CONCERN_SENTINELS},
        {.member_kind = BTSIG_VALUE_UINT8, .member_offset = 2, .wire_type = BTSIG_WIRE_UINT8},
        {.member_kind = BTSIG_VALUE_UINT8,
         .member_offset = 3,
         .concern_data_offset = 4,
         .wire_type = BTSIG_WIRE_UINT8,
         .concerns = BTSIG_CONCERN_SENTINELS},
    };
    btsig_characteristic_descriptor descriptor;
    (void)state;
    btsig_test_init_descriptor(&descriptor, pure, 1, 1);
    descriptor.tables.sentinels = sentinels;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    assert_false(codec_sentinel_encode_needs_value(&descriptor));
    btsig_test_init_descriptor(&descriptor, mixed, 2, 2);
    descriptor.tables.sentinels = sentinels;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    assert_true(codec_sentinel_encode_needs_value(&descriptor));
    btsig_test_init_descriptor(&descriptor, date_of_birth, 3, 4);
    descriptor.tables.sentinels = sentinels;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    assert_true(codec_sentinel_encode_needs_value(&descriptor));
}

static void test_schema_rfu_word_still_rejects_nonzero_on_send(void** state) {
    static const uint8_t concerns[] = {BTSIG_CONCERN_DATA_RANGE(0, 0)};
    btsig_characteristic_descriptor descriptor;
    btsig_field_row row;
    MeasuredWire measured = {.fixed_octets = 1};
    uint8_t value = 1;
    uint8_t output = 99;
    CodecSink sink = {&output, 1, true};
    size_t produced = 0;
    (void)state;
    prepare_descriptor(&descriptor, &row);
    row.concerns = BTSIG_CONCERN_RANGE;
    row.rfu = 1;
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_OK, &value, &sink, &measured, &produced),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(output, 99);
    value = 0;
    btsig_test_assert_error(codec_encode_fields(&descriptor, BTSIG_OK, &value, &sink, &measured, &produced), BTSIG_OK);
    assert_int_equal(output, 0);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_encodes_scalar),
        cmocka_unit_test(test_encode_rejects_range_and_small_buffer),
        cmocka_unit_test(test_encode_writes_declared_sentinel_status),
        cmocka_unit_test(test_encode_rejects_undeclared_status),
        cmocka_unit_test(test_encode_rejects_own_sentinel_raw_on_measurement_encode),
        cmocka_unit_test(test_encode_stamps_only_matching_sentinel_fields),
        cmocka_unit_test(test_encode_stamps_unique_meaning_when_value_is_not_sentinel_raw),
        cmocka_unit_test(test_sentinel_encode_needs_value_when_any_field_omits_schema_meaning),
        cmocka_unit_test(test_sentinel_encode_needs_value_for_pure_mixed_and_date_of_birth),
        cmocka_unit_test(test_schema_rfu_word_still_rejects_nonzero_on_send),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
