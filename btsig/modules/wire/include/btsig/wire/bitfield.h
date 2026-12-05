#ifndef BTSIG_WIRE_BITFIELD_H
#define BTSIG_WIRE_BITFIELD_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define BTSIG_WIRE_WORD_BITS ((uint8_t)64)

// Mask of the low `width` bits. Zero for width 0; all bits for width 64 or more.
uint64_t btsig_wire_low_mask(uint8_t width);

// The `width` bits of `value` that start at bit `offset`, shifted down to bit 0.
// A field that starts at or beyond bit 64 is zero.
uint64_t btsig_wire_extract(uint64_t value, uint8_t offset, uint8_t width);

// The low `width` bits of `value` read as a two's complement integer (Core Specification 6.3, Volume 1, Part E,
// Section 2.9.1). Bits above `width` are ignored. Zero for width 0; `value` as int64_t for width 64 or more.
int64_t btsig_wire_sign_extend(uint64_t value, uint8_t width);

// The low `width` bits of the two's complement representation of `value`. The inverse of btsig_wire_sign_extend.
uint64_t btsig_wire_twos_complement(int64_t value, uint8_t width);

#ifdef __cplusplus
}
#endif

#endif // BTSIG_WIRE_BITFIELD_H
