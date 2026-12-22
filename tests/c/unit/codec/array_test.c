#include <string.h>

#include "internal.h"
#include "test_support.h"

static void test_unrestricted_octets_round_trip(void** state) {
    const uint8_t wire[] = {0x10, 0x20};
    const FieldRefs refs = {"samples", NULL, NULL};
    btsig_field_descriptor field = {0};
    uint8_t output[6] = {0};
    uint8_t encoded[2] = {0};
    uint16_t length = 0;
    size_t octet = 0;
    (void)state;

    btsig_test_init_field(&field, BTSIG_VALUE_UINT8, BTSIG_WIRE_UINT8, 0);
    field.limits.raw_minimum = 0;
    field.limits.raw_maximum = UINT8_MAX;
    field.wire.array_minimum = 1;
    field.wire.array_capacity = 4;
    btsig_test_assert_error(codec_decode_array((btsig_bytes){wire, 2}, output, &field, &refs, 0, &octet), BTSIG_OK);
    assert_int_equal(octet, 2);
    memcpy(&length, output, sizeof length);
    assert_int_equal(length, 2);
    assert_memory_equal(output + sizeof(uint16_t), wire, sizeof wire);

    octet = 0;
    CodecSink sink = {encoded, sizeof encoded, true};
    btsig_test_assert_error(codec_encode_array(output, &sink, &field, &refs, 0, &octet), BTSIG_OK);
    assert_int_equal(octet, 2);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_array_rejects_lengths_and_values(void** state) {
    const uint8_t wire[] = {10, 0, 21, 0};
    const FieldRefs refs = {"samples", NULL, NULL};
    btsig_field_descriptor field = {0};
    uint8_t output[10] = {0};
    uint16_t length = 0;
    size_t octet = 0;
    (void)state;

    btsig_test_init_field(&field, BTSIG_VALUE_UINT16, BTSIG_WIRE_UINT16, 0);
    field.limits.raw_minimum = 10;
    field.limits.raw_maximum = 20;
    field.wire.array_minimum = 1;
    field.wire.array_capacity = 2;
    btsig_test_assert_error(codec_decode_array((btsig_bytes){wire, 3}, output, &field, &refs, 0, &octet),
                            BTSIG_LENGTH_MISMATCH);
    assert_int_equal(octet, 0);
    octet = 0;
    btsig_test_assert_error(codec_decode_array((btsig_bytes){wire, 4}, output, &field, &refs, 0, &octet),
                            BTSIG_OUT_OF_RANGE);
    memcpy(&length, output, sizeof length);
    assert_int_equal(length, 2);
}

static void test_fixed_count_leaves_the_following_octets(void** state) {
    const uint8_t wire[] = {0x10, 0x20, 0x99};
    const FieldRefs refs = {"samples", NULL, NULL};
    btsig_field_descriptor field = {0};
    uint8_t output[8] = {0};
    uint16_t length = 0;
    size_t octet = 0;
    (void)state;
    btsig_test_init_field(&field, BTSIG_VALUE_UINT8, BTSIG_WIRE_UINT8, 0);
    field.limits.raw_minimum = 0;
    field.limits.raw_maximum = UINT8_MAX;
    field.wire.array_minimum = 2;
    field.wire.array_capacity = 2;
    btsig_test_assert_error(codec_decode_array((btsig_bytes){wire, sizeof wire}, output, &field, &refs, 0, &octet),
                            BTSIG_OK);
    assert_int_equal(octet, 2);
    memcpy(&length, output, sizeof length);
    assert_int_equal(length, 2);
    assert_memory_equal(output + sizeof length, wire, 2);
}

static void test_array_encode_checks_prefix_and_capacity(void** state) {
    const uint8_t member[] = {2, 0, 0x01, 0x02};
    const FieldRefs refs = {"samples", NULL, NULL};
    btsig_field_descriptor field = {0};
    uint8_t encoded[2] = {0xAA, 0xAA};
    const uint8_t unchanged[2] = {0xAA, 0xAA};
    size_t octet = 0;
    (void)state;
    btsig_test_init_field(&field, BTSIG_VALUE_UINT8, BTSIG_WIRE_UINT8, 0);
    field.limits.raw_minimum = 0;
    field.limits.raw_maximum = UINT8_MAX;
    field.wire.array_minimum = 1;
    field.wire.array_capacity = 2;
    field.wire.count_prefixed = 1;
    CodecSink sink = {encoded, sizeof encoded, true};
    btsig_test_assert_error(codec_encode_array(member, &sink, &field, &refs, 1, &octet), BTSIG_LENGTH_MISMATCH);
    assert_memory_equal(encoded, unchanged, sizeof encoded);
    sink.size = 1;
    btsig_test_assert_error(codec_encode_array(member, &sink, &field, &refs, 2, &octet), BTSIG_BUFFER_TOO_SMALL);
}

static void test_uint48_array_stores_uint64_elements(void** state) {
    const uint8_t wire[] = {0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F};
    const FieldRefs refs = {"addresses", NULL, NULL};
    btsig_field_descriptor field = {0};
    uint8_t output[8 + (2 * sizeof(uint64_t))] = {0};
    uint8_t encoded[sizeof wire] = {0};
    uint16_t length = 0;
    uint64_t first = 0;
    uint64_t second = 0;
    size_t octet = 0;
    (void)state;

    btsig_test_init_field(&field, BTSIG_VALUE_UINT64, BTSIG_WIRE_UINT48, 0);
    field.limits.raw_minimum = 0;
    field.limits.raw_maximum = 0xFFFFFFFFFFFF;
    field.wire.array_minimum = 1;
    field.wire.array_capacity = 2;
    btsig_test_assert_error(codec_decode_array((btsig_bytes){wire, sizeof wire}, output, &field, &refs, 0, &octet),
                            BTSIG_OK);
    memcpy(&length, output, sizeof length);
    memcpy(&first, output + codec_array_data_offset(&field), sizeof first);
    memcpy(&second, output + codec_array_data_offset(&field) + sizeof first, sizeof second);
    assert_int_equal(length, 2);
    assert_int_equal(first, 0x060504030201ULL);
    assert_int_equal(second, 0x0F0E0D0C0B0AULL);

    octet = 0;
    CodecSink sink = {encoded, sizeof encoded, true};
    btsig_test_assert_error(codec_encode_array(output, &sink, &field, &refs, 0, &octet), BTSIG_OK);
    assert_memory_equal(encoded, wire, sizeof wire);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_unrestricted_octets_round_trip),
        cmocka_unit_test(test_array_rejects_lengths_and_values),
        cmocka_unit_test(test_fixed_count_leaves_the_following_octets),
        cmocka_unit_test(test_array_encode_checks_prefix_and_capacity),
        cmocka_unit_test(test_uint48_array_stores_uint64_elements),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
