#ifndef BTSIG_SCHEMA_CONCERN_H
#define BTSIG_SCHEMA_CONCERN_H

#include <stdint.h>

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
    BTSIG_CONCERN_ARRAY = 1U << 8,
    // Mask of leading-field codes that present the row.
    BTSIG_CONCERN_PRESENCE_CODES = 1U << 9,
} btsig_concern;

#define BTSIG_CONCERN_COUNT 10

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
#define BTSIG_CONCERN_DATA_ARRAY(minimum, capacity, prefixed)                                                          \
    BTSIG_CONCERN_LE16(minimum), BTSIG_CONCERN_LE16(capacity), BTSIG_CONCERN_OCTET(prefixed, 0)
#define BTSIG_CONCERN_DATA_SLICE(bit_offset, bit_width)                                                                \
    BTSIG_CONCERN_OCTET(bit_offset, 0), BTSIG_CONCERN_OCTET(bit_width, 0)
#define BTSIG_CONCERN_DATA_PRESENCE_CODES(mask) BTSIG_CONCERN_LE16(mask)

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
    // 1 when the schema describes this field as Reserved for Future Use. Not inferred from a closed range.
    uint8_t rfu;
} btsig_field_row;

#endif
