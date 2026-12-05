#include "btsig/types/utf8_text.h"
#include "btsig/types/uuid.h"

#include <string.h>

#include "internal.h"
#include "test_support.h"

static void test_utf8_decode_and_encode(void** state) {
    const uint8_t wire[] = {'H', 'i'};
    uint8_t output[8] = {0};
    uint8_t encoded[2] = {0};
    btsig_field_descriptor field = {0};
    const FieldRefs refs = {"text", NULL, NULL};
    size_t octet = 0;
    uint16_t length = 0;
    (void)state;
    btsig_test_init_field(&field, BTSIG_VALUE_UTF8, BTSIG_WIRE_UTF8, 0);
    field.wire.utf8_capacity = 4;
    btsig_test_assert_error(codec_decode_tail((btsig_bytes){wire, sizeof wire}, output, &field, &refs, &octet),
                            BTSIG_OK);
    assert_int_equal(octet, sizeof wire);
    memcpy(&length, output, sizeof length);
    assert_int_equal(length, sizeof wire);
    assert_memory_equal(output + 2, wire, sizeof wire);
    octet = 0;
    CodecSink sink = {encoded, sizeof encoded, true};
    btsig_test_assert_error(codec_encode_tail(output, &sink, &field, &refs, &octet), BTSIG_OK);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_uuid_widths_and_failures(void** state) {
    const uint8_t wire16[] = {0x19, 0x2A};
    uint8_t output[sizeof(btsig_uuid)] = {0};
    btsig_field_descriptor field = {0};
    const FieldRefs refs = {"uuid", NULL, NULL};
    size_t octet = 0;
    (void)state;
    btsig_test_init_field(&field, BTSIG_VALUE_UUID, BTSIG_WIRE_GATT_UUID, 0);
    btsig_test_assert_error(codec_decode_tail((btsig_bytes){wire16, 1}, output, &field, &refs, &octet),
                            BTSIG_LENGTH_MISMATCH);
    btsig_test_assert_error(codec_decode_tail((btsig_bytes){wire16, 2}, output, &field, &refs, &octet), BTSIG_OK);
    btsig_uuid uuid;
    memcpy(&uuid, output, sizeof uuid);
    assert_int_equal(uuid.kind, BTSIG_UUID_KIND_16);
    assert_int_equal(uuid.as.u16, 0x2A19);
    uint8_t encoded[2] = {0};
    CodecSink sink = {encoded, sizeof encoded, true};
    octet = 0;
    btsig_test_assert_error(codec_encode_tail(output, &sink, &field, &refs, &octet), BTSIG_OK);
    assert_memory_equal(encoded, wire16, sizeof wire16);
}

static void test_octet_bounds_preserve_destination(void** state) {
    const uint8_t wire[] = {1, 2};
    uint8_t output[4] = {1, 1, 1, 1};
    btsig_field_descriptor field = {0};
    size_t octet = 1;
    (void)state;
    btsig_test_init_field(&field, BTSIG_VALUE_UTF8, BTSIG_WIRE_UTF8, 0);
    btsig_test_assert_error(codec_decode_octets((btsig_bytes){wire, sizeof wire}, output, &field, "text", 2, &octet),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(output[0], 1);
    assert_int_equal(octet, 1);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_utf8_decode_and_encode),
        cmocka_unit_test(test_uuid_widths_and_failures),
        cmocka_unit_test(test_octet_bounds_preserve_destination),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
