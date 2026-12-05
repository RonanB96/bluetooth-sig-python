#ifndef BTSIG_TYPES_UUID_H
#define BTSIG_TYPES_UUID_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

// All 16-bit UUIDs are exactly 2 octets and all 128-bit UUIDs exactly 16 octets
// (Core Specification 6.3, Volume 3, Part G, Section 2.5.4).
enum {
    BTSIG_UUID16_OCTETS = 2,
    BTSIG_UUID128_OCTETS = 16,
};

typedef uint16_t btsig_uuid16;
typedef uint8_t btsig_uuid128[BTSIG_UUID128_OCTETS];

typedef enum btsig_uuid_kind {
    BTSIG_UUID_KIND_16 = 0,
    BTSIG_UUID_KIND_128 = 1,
} btsig_uuid_kind;

// The UUID bytes sit in the struct, so the caller owns no separate buffer.
// `u128` holds the octets in wire order, least significant octet first.
typedef struct btsig_uuid {
    btsig_uuid_kind kind;
    union {
        btsig_uuid16 u16;
        btsig_uuid128 u128;
    } as;
} btsig_uuid;

// Bluetooth_Base_UUID 00000000-0000-1000-8000-00805F9B34FB in wire order. A 16-bit UUID occupies octets 12 and 13.
// (Core Specification 6.3, Volume 3, Part B, Section 2.5.1).
#define BTSIG_BASE_UUID_16_OFFSET 12U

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

static inline void btsig_uuid_expand(const btsig_uuid* uuid, btsig_uuid128 out) {
    if (uuid->kind == BTSIG_UUID_KIND_128) {
        memcpy(out, uuid->as.u128, BTSIG_UUID128_OCTETS);
        return;
    }
    memcpy(out, btsig_uuid_base(), BTSIG_UUID128_OCTETS);
    btsig_uuid16_write(uuid->as.u16, out + BTSIG_BASE_UUID_16_OFFSET);
}

// True when `uuid` is on the Bluetooth_Base_UUID, so it has a 16-bit alias. Only octets 12 and 13 vary.
static inline bool btsig_uuid128_on_base(const btsig_uuid128 uuid) {
    return memcmp(uuid, btsig_uuid_base(), BTSIG_BASE_UUID_16_OFFSET) == 0 &&
           uuid[BTSIG_BASE_UUID_16_OFFSET + 2U] == 0 && uuid[BTSIG_BASE_UUID_16_OFFSET + 3U] == 0;
}

// A 16-bit UUID equals its Bluetooth_Base_UUID expansion. Same-kind UUIDs compare directly; a mixed pair is equal
// only when the 128-bit UUID is on the base and its octets 12 and 13 hold the 16-bit value.
static inline bool btsig_uuid_equal(const btsig_uuid* a, const btsig_uuid* b) {
    if (a->kind == b->kind) {
        if (a->kind == BTSIG_UUID_KIND_16) {
            return a->as.u16 == b->as.u16;
        }
        return memcmp(a->as.u128, b->as.u128, BTSIG_UUID128_OCTETS) == 0;
    }
    const btsig_uuid* short_uuid = a->kind == BTSIG_UUID_KIND_16 ? a : b;
    const btsig_uuid* long_uuid = a->kind == BTSIG_UUID_KIND_16 ? b : a;
    const uint8_t* octets = long_uuid->as.u128;
    return btsig_uuid128_on_base(octets) && btsig_uuid16_read(octets + BTSIG_BASE_UUID_16_OFFSET) == short_uuid->as.u16;
}

#endif
