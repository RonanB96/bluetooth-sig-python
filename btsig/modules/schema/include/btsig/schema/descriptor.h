#ifndef BTSIG_SCHEMA_DESCRIPTOR_H
#define BTSIG_SCHEMA_DESCRIPTOR_H

#include "btsig/types/status.h"

#include <stddef.h>
#include <stdint.h>

#define BTSIG_SCHEMA_VERSION 1

// Stored in a name or unit offset when that string is absent.
#define BTSIG_NO_TEXT ((uint16_t)0xFFFF)

typedef enum btsig_wire_type {
    BTSIG_WIRE_UINT8 = 0,
    BTSIG_WIRE_UINT16,
    BTSIG_WIRE_UINT24,
    BTSIG_WIRE_UINT32,
    BTSIG_WIRE_UINT48,
    BTSIG_WIRE_UINT64,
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
    // A 16-bit or 128-bit UUID. The field is the rest of the value and is 2 or 16 octets long.
    BTSIG_WIRE_GATT_UUID,
} btsig_wire_type;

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
} btsig_field_descriptor;

// Concern bits of a stored row, in concern data order. Each set bit adds the concern's data to the row's run in
// btsig_tables.concern_data, in bit order. The data is little-endian octets with no padding, written with the
// BTSIG_CONCERN_DATA_* macros below and read by codec_field_load.
typedef enum btsig_concern {
    // Raw minimum and maximum. Absent means the raw domain of the wire type, or of the slice width.
    BTSIG_CONCERN_RANGE = 1U << 0,
    // Mask of the bits a flags member may set.
    BTSIG_CONCERN_FLAGS_MASK = 1U << 1,
    // Coefficient, decimal exponent and binary exponent.
    BTSIG_CONCERN_SCALE = 1U << 2,
    // Assigned unit UUID.
    BTSIG_CONCERN_UNIT = 1U << 3,
    // Offset and count into the sentinel table.
    BTSIG_CONCERN_SENTINELS = 1U << 4,
    // Offset and count into the allowed table.
    BTSIG_CONCERN_ALLOWED = 1U << 5,
    // Octet capacity of a utf8 member.
    BTSIG_CONCERN_UTF8 = 1U << 6,
    // Bit offset and bit width within the preceding wire word.
    BTSIG_CONCERN_SLICE = 1U << 7,
} btsig_concern;

#define BTSIG_CONCERN_COUNT 8

// Octet i of a value, least significant first. A negative value is taken modulo 2^64.
#define BTSIG_CONCERN_OCTET(value, i) ((uint8_t)(((uint64_t)(value) >> (8 * (i))) & 0xFFU))
#define BTSIG_CONCERN_LE16(value) BTSIG_CONCERN_OCTET(value, 0), BTSIG_CONCERN_OCTET(value, 1)
#define BTSIG_CONCERN_LE64(value)                                                                                      \
    BTSIG_CONCERN_LE16(value), BTSIG_CONCERN_OCTET(value, 2), BTSIG_CONCERN_OCTET(value, 3),                           \
        BTSIG_CONCERN_OCTET(value, 4), BTSIG_CONCERN_OCTET(value, 5), BTSIG_CONCERN_OCTET(value, 6),                   \
        BTSIG_CONCERN_OCTET(value, 7)

// Concern data of each concern, as it appears in a concern data table: 16, 8, 3, 2, 4, 4, 2 and 2 octets.
#define BTSIG_CONCERN_DATA_RANGE(raw_minimum, raw_maximum)                                                             \
    BTSIG_CONCERN_LE64(raw_minimum), BTSIG_CONCERN_LE64(raw_maximum)
#define BTSIG_CONCERN_DATA_FLAGS_MASK(mask) BTSIG_CONCERN_LE64(mask)
#define BTSIG_CONCERN_DATA_SCALE(coefficient, decimal_exponent, binary_exponent)                                       \
    BTSIG_CONCERN_OCTET(coefficient, 0), BTSIG_CONCERN_OCTET(decimal_exponent, 0),                                     \
        BTSIG_CONCERN_OCTET(binary_exponent, 0)
#define BTSIG_CONCERN_DATA_UNIT(unit_uuid) BTSIG_CONCERN_LE16(unit_uuid)
#define BTSIG_CONCERN_DATA_SENTINELS(table_offset, count) BTSIG_CONCERN_LE16(table_offset), BTSIG_CONCERN_LE16(count)
#define BTSIG_CONCERN_DATA_ALLOWED(table_offset, count) BTSIG_CONCERN_LE16(table_offset), BTSIG_CONCERN_LE16(count)
#define BTSIG_CONCERN_DATA_UTF8(capacity) BTSIG_CONCERN_LE16(capacity)
#define BTSIG_CONCERN_DATA_SLICE(bit_offset, bit_width)                                                                \
    BTSIG_CONCERN_OCTET(bit_offset, 0), BTSIG_CONCERN_OCTET(bit_width, 0)

// Stored per field. Everything optional is concern data, so a field pays only for the concerns it uses.
typedef struct btsig_field_row {
    uint16_t name_offset;
    uint16_t member_offset;
    // Octet offset of this row's run in btsig_tables.concern_data.
    uint16_t concern_data_offset;
    // A bit-or of btsig_concern values.
    uint16_t concerns;
    // A btsig_value_kind enumerator, a btsig_wire_type enumerator, and a presence gate (see btsig_wire_spec).
    uint8_t member_kind;
    uint8_t wire_type;
    uint8_t presence;
    uint8_t reserved;
} btsig_field_row;

// The tables that fields point into.
typedef struct btsig_tables {
    const char* text;
    const btsig_sentinel* sentinels;
    const int64_t* allowed;
    const btsig_field_row* fields;
    const uint8_t* concern_data;
} btsig_tables;

typedef struct btsig_identity {
    uint16_t uuid;
    uint16_t name_offset;
    uint16_t id_offset;
    uint16_t unit_offset;
} btsig_identity;

// The C struct the characteristic decodes into, and how many field rows describe it.
typedef struct btsig_layout {
    uint16_t size;
    uint16_t field_count;
    // Octets in btsig_tables.concern_data.
    uint16_t concern_data_size;
} btsig_layout;

typedef struct btsig_characteristic_descriptor {
    btsig_tables tables;
    btsig_identity identity;
    btsig_layout layout;
} btsig_characteristic_descriptor;

// Every descriptor is flash data, so padding costs once per field row and once per characteristic.
// These bounds are the 64-bit sizes. A larger size means a member added padding; reorder it or update the bound.
enum {
    BTSIG_FIELD_ROW_MAX_SIZE = 12,
    BTSIG_CHARACTERISTIC_DESCRIPTOR_MAX_SIZE = 56,
};

_Static_assert(sizeof(btsig_field_row) <= BTSIG_FIELD_ROW_MAX_SIZE, "btsig_field_row grew");
_Static_assert(sizeof(btsig_characteristic_descriptor) <= BTSIG_CHARACTERISTIC_DESCRIPTOR_MAX_SIZE,
               "btsig_characteristic_descriptor grew");

#endif
