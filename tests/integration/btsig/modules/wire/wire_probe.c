#include "btsig/wire/bitfield.h"
#include "btsig/wire/decimal.h"
#include "btsig/wire/subbyte.h"
#include "btsig/wire/word.h"

#include <math.h>
#include <stdio.h>

#include "medfloat.h"

#define CHECK(condition)                                                                                               \
    do {                                                                                                               \
        if (!(condition)) {                                                                                            \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #condition);                                            \
            return 1;                                                                                                  \
        }                                                                                                              \
    } while (0)

static int check_bitfield(void) {
    CHECK(btsig_wire_low_mask(0) == 0U);
    CHECK(btsig_wire_low_mask(12) == 0x0FFFU);
    CHECK(btsig_wire_low_mask(63) == UINT64_MAX >> 1);
    CHECK(btsig_wire_low_mask(64) == UINT64_MAX);
    CHECK(btsig_wire_low_mask(255) == UINT64_MAX);
    CHECK(btsig_wire_extract(0xABCDU, 4, 8) == 0xBCU);
    CHECK(btsig_wire_extract(UINT64_MAX, 60, 64) == 0xFU);
    CHECK(btsig_wire_extract(UINT64_MAX, 64, 8) == 0U);
    CHECK(btsig_wire_sign_extend(0x7FFU, 12) == 2047);
    CHECK(btsig_wire_sign_extend(0x800U, 12) == -2048);
    CHECK(btsig_wire_sign_extend(0xFFFFFU, 12) == -1);
    CHECK(btsig_wire_sign_extend(1U, 1) == -1);
    CHECK(btsig_wire_sign_extend(0x80U, 0) == 0);
    CHECK(btsig_wire_sign_extend(UINT64_MAX, 64) == -1);
    CHECK(btsig_wire_sign_extend((uint64_t)1 << 63, 64) == INT64_MIN);
    CHECK(btsig_wire_twos_complement(-1, 12) == 0xFFFU);
    CHECK(btsig_wire_twos_complement(-2048, 12) == 0x800U);
    CHECK(btsig_wire_twos_complement(5, 4) == 5U);
    CHECK(btsig_wire_twos_complement(INT64_MIN, 64) == (uint64_t)1 << 63);
    for (int64_t value = -2048; value <= 2047; ++value) {
        CHECK(btsig_wire_sign_extend(btsig_wire_twos_complement(value, 12), 12) == value);
    }
    CHECK(btsig_wire_decade(0) == 1.0);
    CHECK(btsig_wire_decade(3) == 1000.0);
    return 0;
}

static int check_wire_is_signed(void) {
    CHECK(btsig_wire_is_signed(BTSIG_WIRE_SINT8) && btsig_wire_is_signed(BTSIG_WIRE_SINT24));
    CHECK(!btsig_wire_is_signed(BTSIG_WIRE_UINT8) && !btsig_wire_is_signed(BTSIG_WIRE_MEDFLOAT16));
    return 0;
}

static int check_uint5(void) {
    const size_t width = btsig_wire_bit_width(BTSIG_WIRE_UINT5);
    uint8_t packed = 0xA0;
    int64_t decoded = 0;
    CHECK(width == 5);
    CHECK(btsig_wire_write_bits(&packed, 1, 0, width, 31).status == BTSIG_OK && packed == 0xBF);
    CHECK(btsig_wire_read_bits(&packed, 1, 0, width, &decoded).status == BTSIG_OK && decoded == 31);
    CHECK(btsig_wire_write_bits(&packed, 1, 0, width, 32).status == BTSIG_OUT_OF_RANGE);
    CHECK(btsig_wire_read_bits(&packed, 0, 0, width, &decoded).status == BTSIG_INVALID_ARGUMENT);
    return 0;
}

static int check_packed_uints(void) {
    for (uint8_t bits = 1; bits < 8; ++bits) {
        const size_t width = btsig_wire_bit_width(BTSIG_WIRE_PACKED_UINT(bits));
        uint8_t bytes[] = {0xFF, 0xFF};
        int64_t raw = -1;
        CHECK(width == bits);
        const int64_t limit = (int64_t)1 << bits;
        for (int64_t value = limit - 1; value >= 0; --value) {
            CHECK(btsig_wire_write_bits(bytes, 2, 7, width, value).status == BTSIG_OK);
            CHECK(btsig_wire_read_bits(bytes, 2, 7, width, &raw).status == BTSIG_OK && raw == value);
            CHECK((bytes[0] & 0x7F) == 0x7F && (bytes[1] & 0xC0) == 0xC0);
        }
        CHECK(btsig_wire_write_bits(bytes, 2, 7, width, limit).status == BTSIG_OUT_OF_RANGE);
    }
    return 0;
}

static int check_medfloat(void) {
    int64_t raw = 0;
    double value = 0.0;
    CHECK(btsig_wire_encode_medfloat16(123.0, &raw).status == BTSIG_OK);
    CHECK(btsig_wire_decode_medfloat16(raw, &value).status == BTSIG_OK && value == 123.0);
    CHECK(btsig_wire_encode_medfloat16(-0.125, &raw).status == BTSIG_OK);
    CHECK(btsig_wire_decode_medfloat16(raw, &value).status == BTSIG_OK && value == -0.125);
    CHECK(btsig_wire_encode_medfloat32(-123456.0, &raw).status == BTSIG_OK);
    CHECK(btsig_wire_decode_medfloat32(raw, &value).status == BTSIG_OK && value == -123456.0);
    // NRes and the reserved word are not values.
    CHECK(btsig_wire_decode_medfloat16(0x0800, &value).status == BTSIG_OUT_OF_RANGE);
    CHECK(btsig_wire_decode_medfloat16(0x0801, &value).status == BTSIG_OUT_OF_RANGE);
    CHECK(btsig_wire_decode_medfloat16(0x07FE, &value).status == BTSIG_OK && isinf(value) && value > 0.0);
    // A value beyond the mantissa range at every exponent cannot be encoded,
    // however large.
    CHECK(btsig_wire_encode_medfloat16(1.0e300, &raw).status == BTSIG_OUT_OF_RANGE);
    CHECK(btsig_wire_encode_medfloat16(-1.0e11, &raw).status == BTSIG_OUT_OF_RANGE);
    CHECK(btsig_wire_encode_medfloat32(1.0e300, &raw).status == BTSIG_OUT_OF_RANGE);
    CHECK(btsig_wire_encode_medfloat16(1.0, NULL).status == BTSIG_INVALID_ARGUMENT);
    CHECK(btsig_wire_decode_medfloat16(0, NULL).status == BTSIG_INVALID_ARGUMENT);
    return 0;
}

int main(void) {
    if (check_bitfield() || check_wire_is_signed() || check_uint5() || check_packed_uints() || check_medfloat()) {
        return 1;
    }
    puts("wire: OK");
    return 0;
}
