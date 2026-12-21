#ifndef BTSIG_SCHEMA_DESCRIPTOR_H
#define BTSIG_SCHEMA_DESCRIPTOR_H

#include "btsig/schema/concern.h"
#include "btsig/schema/field.h"

#define BTSIG_SCHEMA_VERSION 1

// The tables that fields point into.
typedef struct btsig_tables {
    const char* text;
    const btsig_sentinel* sentinels;
    const int64_t* allowed;
    const btsig_field_row* fields;
    const uint8_t* concern_data;
} btsig_tables;

typedef struct btsig_identity {
    union {
        uint16_t uuid;
        uint16_t ad_type;
    };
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

typedef btsig_characteristic_descriptor btsig_schema_descriptor;

// Completes the incomplete type declared in status.h. Characteristic codecs ignore it.
struct btsig_context {
    const btsig_characteristic_descriptor* attached;
};

// Every descriptor is flash data, so padding costs once per field row and once per characteristic.
// These bounds are the 64-bit sizes. A larger size means a member added padding; reorder it or update the bound.
enum {
    BTSIG_FIELD_ROW_MAX_SIZE = 12,
    BTSIG_SCHEMA_DESCRIPTOR_MAX_SIZE = 56,
    BTSIG_CHARACTERISTIC_DESCRIPTOR_MAX_SIZE = BTSIG_SCHEMA_DESCRIPTOR_MAX_SIZE,
};

_Static_assert(sizeof(btsig_field_row) <= BTSIG_FIELD_ROW_MAX_SIZE, "btsig_field_row grew");
_Static_assert(sizeof(btsig_characteristic_descriptor) <= BTSIG_CHARACTERISTIC_DESCRIPTOR_MAX_SIZE,
               "btsig_characteristic_descriptor grew");

#endif
