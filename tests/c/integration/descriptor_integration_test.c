#include "btsig/schema/concern.h"
#include "btsig/schema/field.h"

#include "internal.h"
#include "test_support.h"

#define MACRO_OCTETS(...) sizeof((const uint8_t[]){__VA_ARGS__})

static void test_concern_and_domain_contracts(void** state) {
    static const size_t expected_octets[BTSIG_CONCERN_COUNT] = {
        MACRO_OCTETS(BTSIG_CONCERN_DATA_RANGE(0, 0)),     MACRO_OCTETS(BTSIG_CONCERN_DATA_FLAGS_MASK(0)),
        MACRO_OCTETS(BTSIG_CONCERN_DATA_SCALE(1, 0, 0)),  MACRO_OCTETS(BTSIG_CONCERN_DATA_UNIT(0)),
        MACRO_OCTETS(BTSIG_CONCERN_DATA_SENTINELS(0, 0)), MACRO_OCTETS(BTSIG_CONCERN_DATA_ALLOWED(0, 0)),
        MACRO_OCTETS(BTSIG_CONCERN_DATA_UTF8(0)),         MACRO_OCTETS(BTSIG_CONCERN_DATA_SLICE(0, 1)),
        MACRO_OCTETS(BTSIG_CONCERN_DATA_ARRAY(1, 16, 1)), MACRO_OCTETS(BTSIG_CONCERN_DATA_PRESENCE_CODES(0)),
    };
    int64_t minimum = 0;
    int64_t maximum = 0;
    (void)state;
    for (size_t bit = 0; bit < BTSIG_CONCERN_COUNT; ++bit) {
        assert_int_equal(codec_concern_octets(bit), expected_octets[bit]);
    }
    assert_true(codec_wire_domain(BTSIG_WIRE_SINT24, 0, &minimum, &maximum));
    assert_int_equal(minimum, -8388608);
    assert_int_equal(maximum, 8388607);
    assert_true(codec_wire_domain(BTSIG_WIRE_UINT16, 5, &minimum, &maximum));
    assert_int_equal(minimum, 0);
    assert_int_equal(maximum, 31);
}

static void test_presence_and_packed_members(void** state) {
    static const uint8_t concerns[] = {
        BTSIG_CONCERN_DATA_FLAGS_MASK(0x78),
        BTSIG_CONCERN_DATA_RANGE(0, 7),
        BTSIG_CONCERN_DATA_SLICE(0, 3),
    };
    btsig_field_row rows[] = {
        {.member_kind = BTSIG_VALUE_UINT8, .wire_type = BTSIG_WIRE_UINT8, .concerns = BTSIG_CONCERN_FLAGS_MASK},
        {.member_kind = BTSIG_VALUE_UINT8,
         .member_offset = 1,
         .concern_data_offset = 8,
         .concerns = BTSIG_CONCERN_RANGE | BTSIG_CONCERN_SLICE,
         .wire_type = BTSIG_WIRE_UINT8},
    };
    btsig_characteristic_descriptor descriptor = {0};
    const uint8_t wire[] = {5};
    uint8_t value[2] = {0};
    MeasuredWire measured;
    (void)state;
    btsig_test_init_descriptor(&descriptor, rows, 2, sizeof value);
    descriptor.tables.concern_data = concerns;
    descriptor.layout.concern_data_size = sizeof concerns;
    btsig_test_assert_error(codec_measure_wire(&descriptor, NULL, &measured), BTSIG_OK);
    btsig_test_assert_error(
        btsig_codec_decode(&descriptor, (btsig_bytes){wire, sizeof wire}, NULL, value, sizeof value), BTSIG_OK);
    assert_int_equal(value[0], 0);
    assert_int_equal(value[1], 5);
    assert_false(codec_present(BTSIG_PRESENT_IF_SET(1), 1));
    assert_true(codec_present(BTSIG_PRESENT_IF_SET(1), 2));
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_concern_and_domain_contracts),
        cmocka_unit_test(test_presence_and_packed_members),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
