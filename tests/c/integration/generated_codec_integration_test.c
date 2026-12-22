#include "btsig/body_composition_feature.h"
#include "btsig/media_player_name.h"
#include "btsig/object_type.h"
#include "btsig/report_map.h"
#include "btsig/rsc_measurement.h"

#include <math.h>
#include <string.h>

#include "test_support.h"

static void test_generated_packed_fields(void** state) {
    const uint8_t wire[] = {0x01, 0xAA, 0xA8, 0xAA};
    btsig_body_composition_feature value = {0};
    uint8_t encoded[4] = {0};
    size_t written = 0;
    (void)state;
    btsig_test_assert_error(btsig_decode_body_composition_feature((btsig_bytes){wire, sizeof wire}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.body_composition_feature, 0x201);
    assert_int_equal(value.weight_measurement_resolution, 5);
    assert_int_equal(value.height_measurement_resolution, 1);
    btsig_test_assert_error(btsig_encode_body_composition_feature(BTSIG_OK, &value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_generated_presence_and_scaled_fields(void** state) {
    const uint8_t both[] = {0x03, 0x00, 0x01, 0x50, 0x64, 0x00, 0x0A, 0x00, 0x00, 0x00};
    const uint8_t neither[] = {0x00, 0x00, 0x01, 0x50};
    btsig_rsc_measurement value = {0};
    uint8_t encoded[sizeof both] = {0};
    size_t written = 0;
    (void)state;
    btsig_test_assert_error(btsig_decode_rsc_measurement((btsig_bytes){both, sizeof both}, NULL, &value), BTSIG_OK);
    assert_float_equal(value.instantaneous_speed, 1.0, 1e-12);
    assert_float_equal(value.instantaneous_stride_length, 1.0, 1e-12);
    assert_float_equal(value.total_distance, 1.0, 1e-12);
    btsig_test_assert_error(btsig_encode_rsc_measurement(BTSIG_OK, &value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, both, sizeof both);
    btsig_test_assert_error(btsig_decode_rsc_measurement((btsig_bytes){neither, sizeof neither}, NULL, &value),
                            BTSIG_OK);
    assert_float_equal(value.instantaneous_stride_length, 0.0, 0.0);
    assert_float_equal(value.total_distance, 0.0, 0.0);
}

static void test_generated_array_utf8_and_uuid(void** state) {
    const uint8_t text[] = {0xC3, 0xA9, 0, 'x'};
    const uint8_t uuid16[] = {0x0D, 0x18};
    btsig_media_player_name name = {0};
    btsig_report_map map = {0};
    btsig_object_type object = {0};
    uint8_t output[16] = {0};
    size_t written = 0;
    (void)state;
    btsig_test_assert_error(btsig_decode_media_player_name((btsig_bytes){text, sizeof text}, NULL, &name), BTSIG_OK);
    btsig_test_assert_error(btsig_decode_report_map((btsig_bytes){text, sizeof text}, NULL, &map), BTSIG_OK);
    assert_int_equal(name.media_player_name.size, sizeof text);
    assert_int_equal(map.report_map.count, sizeof text);
    btsig_test_assert_error(btsig_encode_media_player_name(BTSIG_OK, &name, output, sizeof output, &written), BTSIG_OK);
    assert_memory_equal(output, text, sizeof text);
    btsig_test_assert_error(btsig_decode_object_type((btsig_bytes){uuid16, sizeof uuid16}, NULL, &object), BTSIG_OK);
    assert_int_equal(object.object_type.kind, BTSIG_UUID_KIND_16);
    assert_int_equal(object.object_type.as.u16, 0x180D);
}

static void test_generated_failures_preserve_outputs(void** state) {
    btsig_report_map map = {0};
    btsig_object_type object = {0};
    uint8_t input[513] = {0};
    uint8_t output[16] = {0xAA};
    const uint8_t unchanged[16] = {0xAA};
    size_t written = 77;
    (void)state;
    btsig_test_assert_error(btsig_decode_report_map((btsig_bytes){input, 513}, NULL, &map), BTSIG_LENGTH_MISMATCH);
    btsig_test_assert_error(btsig_decode_object_type((btsig_bytes){input, 3}, NULL, &object), BTSIG_LENGTH_MISMATCH);
    object.object_type.kind = (btsig_uuid_kind)7;
    btsig_test_assert_error(btsig_encode_object_type(BTSIG_OK, &object, output, sizeof output, &written),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(written, 77);
    assert_memory_equal(output, unchanged, 1);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_generated_packed_fields),
        cmocka_unit_test(test_generated_presence_and_scaled_fields),
        cmocka_unit_test(test_generated_array_utf8_and_uuid),
        cmocka_unit_test(test_generated_failures_preserve_outputs),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
