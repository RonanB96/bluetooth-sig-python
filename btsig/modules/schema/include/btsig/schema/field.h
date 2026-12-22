#ifndef BTSIG_SCHEMA_FIELD_H
#define BTSIG_SCHEMA_FIELD_H

#include "btsig/types/status.h"

#include <stddef.h>
#include <stdint.h>

// Stored in a name or unit offset when that string is absent.
#define BTSIG_NO_TEXT ((uint16_t)0xFFFF)

typedef enum btsig_wire_type {
    BTSIG_WIRE_UINT8 = 0,
    BTSIG_WIRE_UINT16,
    BTSIG_WIRE_UINT24,
    BTSIG_WIRE_UINT32,
    BTSIG_WIRE_UINT48,
    BTSIG_WIRE_UINT64,
    BTSIG_WIRE_UINT128,
    BTSIG_WIRE_SIGNED_MAGNITUDE32,
    BTSIG_WIRE_SINT8,
    BTSIG_WIRE_SINT16,
    BTSIG_WIRE_SINT24,
    BTSIG_WIRE_SINT32,
    BTSIG_WIRE_BOOLEAN8,
    BTSIG_WIRE_BOOLEAN16,
    BTSIG_WIRE_BOOLEAN24,
    BTSIG_WIRE_BOOLEAN32,
    BTSIG_WIRE_MEDFLOAT16,
    BTSIG_WIRE_MEDFLOAT32,
    BTSIG_WIRE_FLOAT32,
    BTSIG_WIRE_UTF8,
    BTSIG_WIRE_UINT1,
    BTSIG_WIRE_UINT2,
    BTSIG_WIRE_UINT3,
    // A 16-bit or 128-bit UUID. The field is the rest of the value and is 2 or 16 octets long.
    BTSIG_WIRE_GATT_UUID,
    BTSIG_WIRE_UINT5,
    // Format of the attached characteristic. Width is resolved from context at codec time.
    BTSIG_WIRE_ATTACHED,
} btsig_wire_type;

// Packed unsigned scalar: the descriptor tag carries its width (1..7) in the low bits.
#define BTSIG_WIRE_PACKED_UINT_BASE 0x80U
#define BTSIG_WIRE_PACKED_UINT(width) (BTSIG_WIRE_PACKED_UINT_BASE + (width))

// A field with a presence gate is on the wire only when one bit of the leading field's raw word has a given value.
// Absent fields decode to zero and are not encoded. Zero means the field is always present.
#define BTSIG_PRESENT_ALWAYS ((uint8_t)0)
#define BTSIG_PRESENT_GATED ((uint8_t)0x80)
#define BTSIG_PRESENT_WHEN_CLEAR ((uint8_t)0x40)
#define BTSIG_PRESENT_BIT_MASK ((uint8_t)0x3F)
#define BTSIG_PRESENT_IF_SET(bit) ((uint8_t)(BTSIG_PRESENT_GATED | (bit)))
#define BTSIG_PRESENT_IF_CLEAR(bit) ((uint8_t)(BTSIG_PRESENT_GATED | BTSIG_PRESENT_WHEN_CLEAR | (bit)))

typedef enum btsig_sentinel_meaning {
    BTSIG_SENTINEL_NOT_KNOWN = 0,
    BTSIG_SENTINEL_NOT_VALID = 1,
    BTSIG_SENTINEL_NOT_CONFIGURED = 2,
    BTSIG_SENTINEL_OR_GREATER = 3,
    BTSIG_SENTINEL_NOT_AVAILABLE = 4,
} btsig_sentinel_meaning;

typedef struct btsig_sentinel {
    int64_t raw_value;
    btsig_sentinel_meaning meaning;
} btsig_sentinel;

// A run of entries in one of the characteristic's tables.
typedef struct btsig_table_ref {
    uint16_t offset;
    uint16_t count;
} btsig_table_ref;

// Offset of a field name in the characteristic text table.
typedef struct btsig_text_ref {
    uint16_t name_offset;
} btsig_text_ref;

// The C struct member that holds the decoded value.
typedef struct btsig_member_ref {
    btsig_value_kind kind;
    uint16_t offset;
} btsig_member_ref;

// How the value sits on the wire.
typedef struct btsig_wire_spec {
    // A btsig_wire_type enumerator. Stored in one octet because the table is flash data.
    uint8_t type;
    // Extract these bits from the preceding wire word. Width zero means this row is its own wire value.
    uint8_t bit_offset;
    uint8_t bit_width;
    // BTSIG_PRESENT_ALWAYS, BTSIG_PRESENT_IF_SET(bit), or BTSIG_PRESENT_IF_CLEAR(bit). The bit indexes the raw word of
    // the first field of the characteristic. Gated rows are fixed-width scalars outside any bit-packed group.
    uint8_t presence;
    // Octet maximum of a utf8 member. Zero for every other wire type.
    // The member starts at the member offset: uint16_t size, then uint8_t data[utf8_capacity].
    // The codec copies those octets and checks this capacity. It does not decode UTF-8.
    uint16_t utf8_capacity;
    uint16_t array_minimum;
    uint16_t array_capacity;
    uint8_t count_prefixed;
} btsig_wire_spec;

// member = raw * coefficient * 10^decimal_exponent * 2^binary_exponent
typedef struct btsig_scale_spec {
    int8_t coefficient;
    int8_t decimal_exponent;
    int8_t binary_exponent;
} btsig_scale_spec;

// What a raw wire value may be.
typedef struct btsig_limits_spec {
    int64_t raw_minimum;
    int64_t raw_maximum;
    // Bits that may be set on a flags member. Zero for every other field.
    uint64_t flag_mask;
    btsig_table_ref sentinels;
    btsig_table_ref allowed;
} btsig_limits_spec;

// One field with every concern resolved. The codec fills it from a stored btsig_field_row, so it is working data
// and never stored in flash. A concern the row omits takes its default: the raw domain of the wire type, scale 1,
// and no flag mask, sentinels, allowed codes, unit or slice.
typedef struct btsig_field_descriptor {
    btsig_limits_spec limits;
    btsig_member_ref member;
    btsig_wire_spec wire;
    btsig_scale_spec scale;
    btsig_text_ref text;
    uint16_t unit_uuid;
    // Mask of leading-field codes that present this row. Zero means the bit gate or always-present rule applies.
    uint16_t presence_codes;
    // Attached characteristic member kind when this row stores a scalar value.
    btsig_value_kind scalar_kind;
    uint8_t from_attached;
    // Copied from the stored row: the field is described as Reserved for Future Use.
    uint8_t rfu;
} btsig_field_descriptor;

#endif
