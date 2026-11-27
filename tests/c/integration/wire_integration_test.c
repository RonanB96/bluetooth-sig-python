#include "btsig/schema/field.h"
#include "btsig/wire/bitfield.h"
#include "btsig/wire/decimal.h"
#include "btsig/wire/subbyte.h"
#include "btsig/wire/word.h"

#include <math.h>

#include "medfloat.h"
#include "test_support.h"

static void test_packed_words_across_octets(void** state) {
    uint8_t bytes[] = {0xFF, 0xFF};
    int64_t raw = -1;
    (void)state;
    for (uint8_t width = 1; width < 8; ++width) {
        const int64_t limit = (int64_t)1 << width;
        assert_int_equal(btsig_wire_bit_width(BTSIG_WIRE_PACKED_UINT(width)), width);
        btsig_test_assert_error(btsig_wire_write_bits(bytes, 2, 7, width, limit - 1), BTSIG_OK);
        btsig_test_assert_error(btsig_wire_read_bits(bytes, 2, 7, width, &raw), BTSIG_OK);
        assert_int_equal(raw, limit - 1);
        assert_int_equal(bytes[0] & 0x7F, 0x7F);
        assert_int_equal(bytes[1] & 0xC0, 0xC0);
    }
}

static void test_real_conversion_boundaries(void** state) {
    int64_t raw = 0;
    double value = 0.0;
    (void)state;
    btsig_test_assert_error(btsig_wire_encode_medfloat16(123.0, &raw), BTSIG_OK);
    btsig_test_assert_error(btsig_wire_decode_medfloat16(raw, &value), BTSIG_OK);
    assert_float_equal(value, 123.0, 0.0);
    btsig_test_assert_error(btsig_wire_encode_medfloat16(-0.125, &raw), BTSIG_OK);
    btsig_test_assert_error(btsig_wire_decode_medfloat16(raw, &value), BTSIG_OK);
    assert_float_equal(value, -0.125, 0.0);
    btsig_test_assert_error(btsig_wire_decode_medfloat16(0x07FE, &value), BTSIG_OK);
    assert_true(isinf(value) && value > 0.0);
    btsig_test_assert_error(btsig_wire_decode_medfloat16(0x0800, &value), BTSIG_OUT_OF_RANGE);
    btsig_test_assert_error(btsig_wire_decode_medfloat16(0x0801, &value), BTSIG_OUT_OF_RANGE);
    btsig_test_assert_error(btsig_wire_encode_medfloat32(1e300, &raw), BTSIG_OUT_OF_RANGE);
}

static void test_bitfield_round_trip_range(void** state) {
    (void)state;
    for (int64_t value = -2048; value <= 2047; ++value) {
        assert_int_equal(btsig_wire_sign_extend(btsig_wire_twos_complement(value, 12), 12), value);
    }
    assert_float_equal(btsig_wire_decade(3), 1000.0, 0.0);
    assert_int_equal(btsig_wire_width(BTSIG_WIRE_SINT24), 3);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_packed_words_across_octets),
        cmocka_unit_test(test_real_conversion_boundaries),
        cmocka_unit_test(test_bitfield_round_trip_range),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
