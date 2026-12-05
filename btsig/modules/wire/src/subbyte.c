#include "btsig/wire/subbyte.h"

#include "btsig/schema/field.h"

#include <stdbool.h>

static bool covers(size_t size, size_t bit_offset, size_t width) {
    if (width < BTSIG_WIRE_MIN_SUBBYTE_BITS || width > BTSIG_WIRE_MAX_SUBBYTE_BITS) {
        return false;
    }
    if (bit_offset > SIZE_MAX - (width - 1U)) {
        return false;
    }
    const size_t last = bit_offset + (width - 1U);
    return size > last / BTSIG_WIRE_BITS_PER_OCTET;
}

size_t btsig_wire_bit_width(uint8_t wire) {
    if (wire > BTSIG_WIRE_PACKED_UINT_BASE && wire <= BTSIG_WIRE_PACKED_UINT(BTSIG_WIRE_MAX_SUBBYTE_BITS)) {
        return wire - BTSIG_WIRE_PACKED_UINT_BASE;
    }
    // Accept descriptors emitted before packed widths were encoded in the tag.
    if (wire >= BTSIG_WIRE_UINT1 && wire <= BTSIG_WIRE_UINT3) {
        return wire - BTSIG_WIRE_UINT1 + 1U;
    }
    if (wire == BTSIG_WIRE_UINT5) {
        return BTSIG_WIRE_UINT5_BITS;
    }
    return 0;
}

btsig_error btsig_wire_read_bits(const uint8_t* data, size_t size, size_t bit_offset, size_t width, int64_t* raw) {
    if (raw == NULL || data == NULL || !covers(size, bit_offset, width)) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    uint64_t value = 0;
    for (size_t bit = 0; bit < width; ++bit) {
        const size_t index = bit_offset + bit;
        const uint8_t byte = data[index / BTSIG_WIRE_BITS_PER_OCTET];
        if ((byte & (uint8_t)(1U << (index % BTSIG_WIRE_BITS_PER_OCTET))) != 0) {
            value |= (uint64_t)1 << bit;
        }
    }
    *raw = (int64_t)value;
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_wire_write_bits(uint8_t* out, size_t out_size, size_t bit_offset, size_t width, int64_t raw) {
    if (out == NULL || !covers(out_size, bit_offset, width)) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    const int64_t limit = (int64_t)1 << width;
    if (raw < 0 || raw >= limit) {
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }
    for (size_t bit = 0; bit < width; ++bit) {
        const size_t index = bit_offset + bit;
        uint8_t* octet = &out[index / BTSIG_WIRE_BITS_PER_OCTET];
        const uint8_t mask = (uint8_t)(1U << (index % BTSIG_WIRE_BITS_PER_OCTET));
        *octet = (raw & ((int64_t)1 << bit)) ? (uint8_t)(*octet | mask) : (uint8_t)(*octet & ~mask);
    }
    return btsig_error_from_status(BTSIG_OK);
}
