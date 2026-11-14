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

// Offsets into the characteristic text table.
typedef struct btsig_text_ref {
    uint16_t name;
    uint16_t unit;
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

// No pointers. A field table can stay in flash. Strings, sentinels, and allowed
// values are addressed from the characteristic descriptor that owns this field.
typedef struct btsig_field_descriptor {
    btsig_limits_spec limits;
    btsig_member_ref member;
    btsig_wire_spec wire;
    btsig_scale_spec scale;
    btsig_text_ref text;
    uint16_t unit_uuid;
} btsig_field_descriptor;

// The tables that fields point into.
typedef struct btsig_tables {
    const char* text;
    const btsig_sentinel* sentinels;
    const int64_t* allowed;
    const btsig_field_descriptor* fields;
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
} btsig_layout;

typedef struct btsig_characteristic_descriptor {
    btsig_tables tables;
    btsig_identity identity;
    btsig_layout layout;
} btsig_characteristic_descriptor;

// Every descriptor is flash data, so padding costs once per field row and once per characteristic.
// These bounds are the 64-bit sizes. A larger size means a member added padding; reorder it or update the bound.
enum {
    BTSIG_FIELD_DESCRIPTOR_MAX_SIZE = 56,
    BTSIG_CHARACTERISTIC_DESCRIPTOR_MAX_SIZE = 48,
};

_Static_assert(sizeof(btsig_field_descriptor) <= BTSIG_FIELD_DESCRIPTOR_MAX_SIZE, "btsig_field_descriptor grew");
_Static_assert(sizeof(btsig_characteristic_descriptor) <= BTSIG_CHARACTERISTIC_DESCRIPTOR_MAX_SIZE,
               "btsig_characteristic_descriptor grew");

#endif
