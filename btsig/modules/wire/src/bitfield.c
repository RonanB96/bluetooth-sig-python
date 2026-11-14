#include "btsig/wire/bitfield.h"

uint64_t btsig_wire_low_mask(uint8_t width) {
    if (width >= BTSIG_WIRE_WORD_BITS) {
        return UINT64_MAX;
    }
    return ((uint64_t)1 << width) - 1U;
}

uint64_t btsig_wire_extract(uint64_t value, uint8_t offset, uint8_t width) {
    if (offset >= BTSIG_WIRE_WORD_BITS) {
        return 0;
    }
    return (value >> offset) & btsig_wire_low_mask(width);
}

int64_t btsig_wire_sign_extend(uint64_t value, uint8_t width) {
    if (width == 0) {
        return 0;
    }
    if (width >= BTSIG_WIRE_WORD_BITS) {
        return value <= INT64_MAX ? (int64_t)value : -1 - (int64_t)~value;
    }
    const uint64_t sign = (uint64_t)1 << (width - 1U);
    // Flipping the sign bit then subtracting it moves the sign into the upper bits without a shift of a negative value.
    return (int64_t)((value & btsig_wire_low_mask(width)) ^ sign) - (int64_t)sign;
}

uint64_t btsig_wire_twos_complement(int64_t value, uint8_t width) {
    return (uint64_t)value & btsig_wire_low_mask(width);
}
