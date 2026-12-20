#include "btsig/wire/word.h"

#include "btsig/wire/bitfield.h"
#include "btsig/wire/subbyte.h"

#include <stdbool.h>
#include <stdint.h>
#include <string.h>

enum {
    uint48_octets = 6,
    uint64_octets = 8,
};

bool btsig_wire_is_signed(uint8_t wire) {
    switch (wire) {
    case BTSIG_WIRE_SINT8:
    case BTSIG_WIRE_SINT16:
    case BTSIG_WIRE_SINT24:
    case BTSIG_WIRE_SINT32:
        return true;
    default:
        return false;
    }
}

size_t btsig_wire_width(uint8_t wire) {
    // Indexed by btsig_wire_type. UTF-8, UUID and sub-byte types have no fixed word width.
    static const uint8_t widths[] = {
        [BTSIG_WIRE_UINT8] = 1,
        [BTSIG_WIRE_UINT16] = 2,
        [BTSIG_WIRE_UINT24] = 3,
        [BTSIG_WIRE_UINT32] = 4,
        [BTSIG_WIRE_UINT48] = uint48_octets,
        [BTSIG_WIRE_UINT64] = uint64_octets,
        [BTSIG_WIRE_UINT128] = BTSIG_UINT128_OCTETS,
        [BTSIG_WIRE_SIGNED_MAGNITUDE32] = 4,
        [BTSIG_WIRE_SINT8] = 1,
        [BTSIG_WIRE_SINT16] = 2,
        [BTSIG_WIRE_SINT24] = 3,
        [BTSIG_WIRE_SINT32] = 4,
        [BTSIG_WIRE_BOOLEAN8] = 1,
        [BTSIG_WIRE_BOOLEAN16] = 2,
        [BTSIG_WIRE_BOOLEAN24] = 3,
        [BTSIG_WIRE_BOOLEAN32] = 4,
        [BTSIG_WIRE_MEDFLOAT16] = 2,
        [BTSIG_WIRE_MEDFLOAT32] = 4,
        [BTSIG_WIRE_FLOAT32] = 4,
    };
    if (wire >= (uint8_t)(sizeof widths / sizeof widths[0])) {
        return 0;
    }
    return widths[wire];
}

bool btsig_wire_is_real(uint8_t wire) {
    return wire == BTSIG_WIRE_MEDFLOAT16 || wire == BTSIG_WIRE_MEDFLOAT32 || wire == BTSIG_WIRE_FLOAT32;
}

static btsig_error read_signed_magnitude32(const uint8_t* data, size_t size, int64_t* raw) {
    if (data == NULL || raw == NULL || size < 4U) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    uint32_t bits = 0;
    for (size_t index = 0; index < 4U; ++index) {
        bits |= (uint32_t)data[index] << (index * BTSIG_WIRE_BITS_PER_OCTET);
    }
    // The sign bit alone is negative zero. Indoor Positioning Service 1.0 uses it as not configured.
    if (bits == (uint32_t)INT32_MIN) {
        *raw = (int64_t)bits;
        return btsig_error_from_status(BTSIG_OK);
    }
    const uint32_t magnitude = bits & (uint32_t)INT32_MAX;
    *raw = (bits & (uint32_t)INT32_MIN) != 0U ? -(int64_t)magnitude : (int64_t)magnitude;
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_wire_read(const uint8_t* data, size_t size, uint8_t wire, int64_t* raw) {
    if (wire == BTSIG_WIRE_SIGNED_MAGNITUDE32) {
        return read_signed_magnitude32(data, size, raw);
    }
    const size_t octets = btsig_wire_width(wire);
    // btsig_wire_width returns 0 for an unknown enumerator, and a width above 8 shifts a byte out of uint64_t.
    if (raw == NULL || octets == 0 || octets > sizeof(uint64_t) || data == NULL || size < octets) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    uint64_t bits = 0;
    for (size_t index = 0; index < octets; ++index) {
        const uint32_t shift = (uint32_t)index * BTSIG_WIRE_BITS_PER_OCTET;
        bits |= (uint64_t)data[index] << shift;
    }
    if (!btsig_wire_is_signed(wire)) {
        if (bits > (uint64_t)INT64_MAX) {
            return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
        }
        *raw = (int64_t)bits;
        return btsig_error_from_status(BTSIG_OK);
    }
    // Two's complement, sign bit most significant (Core Specification 6.3, Volume 1, Part E, Section 2.9.1).
    *raw = btsig_wire_sign_extend(bits, (uint8_t)(octets * BTSIG_WIRE_BITS_PER_OCTET));
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_wire_write_signed_magnitude32(uint8_t* out, size_t out_size, int64_t raw) {
    if (out == NULL || out_size < 4U || raw < -INT32_MAX || raw > INT32_MAX) {
        return btsig_error_from_status(raw < -INT32_MAX || raw > INT32_MAX ? BTSIG_OUT_OF_RANGE
                                                                           : BTSIG_INVALID_ARGUMENT);
    }
    uint32_t bits = raw < 0 ? (uint32_t)(-raw) : (uint32_t)raw;
    if (raw < 0) {
        bits |= (uint32_t)INT32_MIN;
    }
    for (size_t index = 0; index < 4U; ++index) {
        out[index] = (uint8_t)(bits >> (index * BTSIG_WIRE_BITS_PER_OCTET));
    }
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_wire_write(uint8_t* out, size_t out_size, int64_t raw) {
    // A shift of 64 bits or more is undefined for uint64_t.
    if (out == NULL || out_size == 0 || out_size > sizeof(uint64_t)) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    const uint64_t bits = (uint64_t)raw;
    for (size_t index = 0; index < out_size; ++index) {
        const uint32_t shift = (uint32_t)index * BTSIG_WIRE_BITS_PER_OCTET;
        out[index] = (uint8_t)(bits >> shift);
    }
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_wire_read_uint128(const uint8_t* data, size_t size, btsig_uint128 out) {
    if (data == NULL || out == NULL || size < BTSIG_UINT128_OCTETS) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    memcpy(out, data, BTSIG_UINT128_OCTETS);
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_wire_write_uint128(uint8_t* out, size_t out_size, const btsig_uint128 value) {
    if (out == NULL || value == NULL || out_size < BTSIG_UINT128_OCTETS) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    memcpy(out, value, BTSIG_UINT128_OCTETS);
    return btsig_error_from_status(BTSIG_OK);
}
