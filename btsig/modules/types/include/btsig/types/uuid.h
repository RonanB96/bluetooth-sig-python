#ifndef BTSIG_TYPES_UUID_H
#define BTSIG_TYPES_UUID_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

// All 16-bit UUIDs are exactly 2 octets and all 128-bit UUIDs exactly 16 octets
// (Core Specification 6.3, Volume 3, Part G, Section 2.5.4). A 32-bit UUID is a
// 32-bit alias, so its wire form is 4 octets (Volume 3, Part B, Section 2.5.1).
enum {
    BTSIG_UUID16_OCTETS = 2,
    BTSIG_UUID32_OCTETS = 4,
    BTSIG_UUID128_OCTETS = 16,
};

typedef uint16_t btsig_uuid16;
typedef uint32_t btsig_uuid32;
typedef uint8_t btsig_uuid128[BTSIG_UUID128_OCTETS];

// The numeric values are part of the ABI. 32-bit is added after the existing kinds.
typedef enum btsig_uuid_kind {
    BTSIG_UUID_KIND_16 = 0,
    BTSIG_UUID_KIND_128 = 1,
    BTSIG_UUID_KIND_32 = 2,
} btsig_uuid_kind;

// The UUID bytes sit in the struct, so the caller owns no separate buffer.
// `u16` and `u32` are host values. `u128` holds the octets in wire order, least significant octet first.
typedef struct btsig_uuid {
    btsig_uuid_kind kind;
    union {
        btsig_uuid16 u16;
        btsig_uuid32 u32;
        btsig_uuid128 u128;
    } as;
} btsig_uuid;

// Bluetooth_Base_UUID 00000000-0000-1000-8000-00805F9B34FB in wire order.
// A 16-bit UUID occupies octets 12 and 13. A 32-bit UUID occupies octets 12 to 15.
// Both aliases are value * 2^96 added to the base, least significant octet first.
// (Core Specification 6.3, Volume 3, Part B, Section 2.5.1).
#define BTSIG_BASE_UUID_16_OFFSET (BTSIG_UUID128_OCTETS - BTSIG_UUID32_OCTETS)

static inline const uint8_t* btsig_uuid_base(void) {
    static const btsig_uuid128 base = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                       0x00, 0x10, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
    return base;
}

enum {
    BTSIG_UUID_OCTET_BITS = 8,
    BTSIG_UUID_OCTET_MASK = 0xFF,
};

// A 16-bit UUID on the wire is least significant octet first.
static inline void btsig_uuid16_write(btsig_uuid16 value, uint8_t* out) {
    out[0] = (uint8_t)(value & BTSIG_UUID_OCTET_MASK);
    out[1] = (uint8_t)(value >> BTSIG_UUID_OCTET_BITS);
}

static inline btsig_uuid16 btsig_uuid16_read(const uint8_t* octets) {
    return (btsig_uuid16)(octets[0] | ((unsigned)octets[1] << BTSIG_UUID_OCTET_BITS));
}

// A 32-bit UUID on the wire is least significant octet first. Its low 16 bits are the 16-bit alias.
static inline void btsig_uuid32_write(btsig_uuid32 value, uint8_t* out) {
    const unsigned upper_shift = BTSIG_UUID16_OCTETS * BTSIG_UUID_OCTET_BITS;
    btsig_uuid16_write((btsig_uuid16)value, out);
    btsig_uuid16_write((btsig_uuid16)(value >> upper_shift), out + BTSIG_UUID16_OCTETS);
}

static inline btsig_uuid32 btsig_uuid32_read(const uint8_t* octets) {
    const unsigned upper_shift = BTSIG_UUID16_OCTETS * BTSIG_UUID_OCTET_BITS;
    const btsig_uuid16 low = btsig_uuid16_read(octets);
    const btsig_uuid16 high = btsig_uuid16_read(octets + BTSIG_UUID16_OCTETS);
    return (btsig_uuid32)low | ((btsig_uuid32)high << upper_shift);
}

static inline void btsig_uuid_expand(const btsig_uuid* uuid, btsig_uuid128 out) {
    if (uuid->kind == BTSIG_UUID_KIND_128) {
        memcpy(out, uuid->as.u128, BTSIG_UUID128_OCTETS);
        return;
    }
    memcpy(out, btsig_uuid_base(), BTSIG_UUID128_OCTETS);
    if (uuid->kind == BTSIG_UUID_KIND_32) {
        btsig_uuid32_write(uuid->as.u32, out + BTSIG_BASE_UUID_16_OFFSET);
        return;
    }
    btsig_uuid16_write(uuid->as.u16, out + BTSIG_BASE_UUID_16_OFFSET);
}

// True when `uuid` is a 16-bit alias of Bluetooth_Base_UUID. The 32-bit alias occupies octets 12 to 15;
// a 16-bit alias is that field with the upper 16 bits zero. A non-zero upper half is not a 16-bit UUID.
// (Core Specification 6.3, Volume 3, Part B, Section 2.5.1).
static inline bool btsig_uuid128_on_base(const btsig_uuid128 uuid) {
    const unsigned upper_shift = BTSIG_UUID16_OCTETS * BTSIG_UUID_OCTET_BITS;
    const btsig_uuid32 alias = btsig_uuid32_read(uuid + BTSIG_BASE_UUID_16_OFFSET);
    return memcmp(uuid, btsig_uuid_base(), BTSIG_BASE_UUID_16_OFFSET) == 0 && (alias >> upper_shift) == 0;
}

// True when `uuid` is an assigned 16-bit UUID, a 32-bit alias that zero-extends that 16-bit value,
// or the SIG-base 128-bit form. A 32-bit alias with a non-zero upper half is not a 16-bit UUID.
// (Core Specification 6.3, Volume 3, Part B, Section 2.5.1).
static inline bool btsig_uuid_as_uuid16(const btsig_uuid* uuid, uint16_t* value) {
    if (uuid->kind == BTSIG_UUID_KIND_16) {
        *value = uuid->as.u16;
        return true;
    }
    if (uuid->kind == BTSIG_UUID_KIND_32 && uuid->as.u32 <= UINT16_MAX) {
        *value = (uint16_t)uuid->as.u32;
        return true;
    }
    if (uuid->kind == BTSIG_UUID_KIND_128 && btsig_uuid128_on_base(uuid->as.u128)) {
        *value = btsig_uuid16_read(uuid->as.u128 + BTSIG_BASE_UUID_16_OFFSET);
        return true;
    }
    return false;
}

// Same-kind UUIDs compare directly. Different kinds compare as Bluetooth_Base_UUID expansions: a 16-bit
// UUID is the 32-bit value with the upper 16 bits zero, and either equals a 128-bit UUID only when that
// UUID is the base plus the alias. A 128-bit UUID with a non-zero upper half is not a 16-bit UUID.
// (Core Specification 6.3, Volume 3, Part B, Section 2.5.1).
static inline bool btsig_uuid_equal(const btsig_uuid* a, const btsig_uuid* b) {
    if (a->kind == b->kind) {
        if (a->kind == BTSIG_UUID_KIND_16) {
            return a->as.u16 == b->as.u16;
        }
        if (a->kind == BTSIG_UUID_KIND_32) {
            return a->as.u32 == b->as.u32;
        }
        return memcmp(a->as.u128, b->as.u128, BTSIG_UUID128_OCTETS) == 0;
    }
    if (a->kind == BTSIG_UUID_KIND_32 || b->kind == BTSIG_UUID_KIND_32) {
        const btsig_uuid* other = a->kind == BTSIG_UUID_KIND_32 ? b : a;
        const btsig_uuid32 value = a->kind == BTSIG_UUID_KIND_32 ? a->as.u32 : b->as.u32;
        if (other->kind == BTSIG_UUID_KIND_16) {
            return value == (btsig_uuid32)other->as.u16;
        }
        if (other->kind == BTSIG_UUID_KIND_128) {
            const uint8_t* octets = other->as.u128;
            return memcmp(octets, btsig_uuid_base(), BTSIG_BASE_UUID_16_OFFSET) == 0 &&
                   btsig_uuid32_read(octets + BTSIG_BASE_UUID_16_OFFSET) == value;
        }
        return false;
    }
    const btsig_uuid* short_uuid = a->kind == BTSIG_UUID_KIND_16 ? a : b;
    const btsig_uuid* long_uuid = a->kind == BTSIG_UUID_KIND_16 ? b : a;
    const uint8_t* octets = long_uuid->as.u128;
    return btsig_uuid128_on_base(octets) && btsig_uuid16_read(octets + BTSIG_BASE_UUID_16_OFFSET) == short_uuid->as.u16;
}

#endif
