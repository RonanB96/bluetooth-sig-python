#include "btsig/wire/subbyte.h"
#include "btsig/wire/word.h"

#include "internal.h"

// Add one non-slice field to the measured layout. False means the descriptor is malformed.
static bool measure_field(const btsig_characteristic_descriptor* descriptor, size_t index, MeasuredWire* measured,
                          size_t* packed_bits) {
    const btsig_field_descriptor* field = &descriptor->tables.fields[index];
    const size_t bits = btsig_wire_bit_width(field->wire.type);
    if (bits != 0) {
        if (measured->utf8_tail || measured->fixed_octets != 0) {
            return false;
        }
        measured->bit_packed = true;
        *packed_bits += bits;
        return true;
    }
    if (measured->bit_packed) {
        return false;
    }
    if (field->wire.type == BTSIG_WIRE_UTF8) {
        // The UTF-8 value is the remaining octets, so it has to be the last field.
        if (measured->utf8_tail || index + 1 != descriptor->layout.field_count || field->wire.utf8_capacity == 0) {
            return false;
        }
        measured->utf8_tail = true;
        measured->utf8_capacity = field->wire.utf8_capacity;
        return true;
    }
    if (field->wire.type == BTSIG_WIRE_GATT_UUID) {
        // The UUID is the remaining octets, so it has to be the last field.
        if (index + 1 != descriptor->layout.field_count) {
            return false;
        }
        measured->uuid_tail = true;
        return true;
    }
    const size_t field_width = btsig_wire_width(field->wire.type);
    if (field_width == 0 || measured->fixed_octets > SIZE_MAX - field_width) {
        return false;
    }
    measured->fixed_octets += field_width;
    return true;
}

btsig_error codec_measure_wire(const btsig_characteristic_descriptor* descriptor, MeasuredWire* measured) {
    *measured = (MeasuredWire){0};
    const btsig_error invalid = codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    const btsig_tables* tables = &descriptor->tables;
    if (descriptor->layout.field_count != 0 && tables->fields == NULL) {
        return invalid;
    }
    size_t packed_bits = 0;
    uint64_t occupied = 0;
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        const btsig_field_descriptor* field = &tables->fields[index];
        if (field->wire.bit_width != 0) {
            if (!codec_slice_valid(descriptor, index, &occupied)) {
                return invalid;
            }
            continue;
        }
        occupied = field->limits.flag_mask;
        if (!measure_field(descriptor, index, measured, &packed_bits)) {
            return invalid;
        }
    }
    if (measured->bit_packed) {
        if (packed_bits == 0 || packed_bits % BTSIG_WIRE_BITS_PER_OCTET != 0) {
            return invalid;
        }
        measured->fixed_octets = packed_bits / BTSIG_WIRE_BITS_PER_OCTET;
    }
    return codec_make_error(BTSIG_OK, NULL, (btsig_bytes){0});
}
