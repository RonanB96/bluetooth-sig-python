#include "btsig/wire/subbyte.h"
#include "btsig/wire/word.h"

#include <stddef.h>

#include "internal.h"

// An optional attached row has no wire width until a present operand is resolved.
static bool optional_attached(const btsig_field_descriptor* field) {
    return field->wire.type == BTSIG_WIRE_ATTACHED &&
           (field->wire.presence != BTSIG_PRESENT_ALWAYS || field->presence_codes != 0U);
}

// A gated row follows the leading field and is a fixed-width scalar the leading word can address.
static bool gate_valid(const btsig_characteristic_descriptor* descriptor, size_t index,
                       const btsig_field_descriptor* field) {
    btsig_field_descriptor leader;
    if (index == 0 || !codec_field_load(descriptor, 0, &leader)) {
        return false;
    }
    const btsig_wire_type type = field->wire.type;
    // A packed slice may carry the same gate as its parent word. Sub-byte scalars stay ungated.
    if ((field->wire.bit_width == 0 && btsig_wire_bit_width(type) != 0) || type == BTSIG_WIRE_UTF8 ||
        type == BTSIG_WIRE_GATT_UUID || leader.wire.bit_width != 0 || btsig_wire_bit_width(leader.wire.type) != 0) {
        return false;
    }
    const size_t leader_bits = btsig_wire_width(leader.wire.type) * BTSIG_WIRE_BITS_PER_OCTET;
    return (field->wire.presence & BTSIG_PRESENT_GATED) != 0 &&
           (size_t)(field->wire.presence & BTSIG_PRESENT_BIT_MASK) < leader_bits;
}

// Add one non-slice field to the measured layout. False means the descriptor is malformed.
static bool array_member_valid(btsig_wire_type wire, btsig_value_kind member) {
    return ((wire == BTSIG_WIRE_UINT8 || wire == BTSIG_WIRE_BOOLEAN8) && member == BTSIG_VALUE_UINT8) ||
           (wire == BTSIG_WIRE_UINT16 && member == BTSIG_VALUE_UINT16) ||
           (wire == BTSIG_WIRE_UINT32 && member == BTSIG_VALUE_UINT32) ||
           (wire == BTSIG_WIRE_SINT8 && member == BTSIG_VALUE_SINT8) ||
           (wire == BTSIG_WIRE_SINT16 && member == BTSIG_VALUE_SINT16) ||
           (wire == BTSIG_WIRE_SINT32 && member == BTSIG_VALUE_SINT32) ||
           (wire == BTSIG_WIRE_UINT48 && member == BTSIG_VALUE_UINT64) ||
           (wire == BTSIG_WIRE_UINT128 && member == BTSIG_VALUE_UINT128);
}

static bool array_shape_valid(const btsig_field_descriptor* field) {
    const btsig_wire_spec* wire = &field->wire;
    const size_t width = btsig_wire_width(wire->type);
    if (width == 0 || wire->array_minimum > wire->array_capacity || wire->count_prefixed > 1 || wire->bit_width) {
        return false;
    }
    return wire->array_capacity <= ATT_MAX_VALUE_OCTETS / width && array_member_valid(wire->type, field->member.kind);
}

static bool array_prefix_type(uint8_t type) {
    return type == BTSIG_WIRE_UINT8 || type == BTSIG_WIRE_UINT16 || type == BTSIG_WIRE_UINT32;
}

static bool array_prefix_valid(const btsig_characteristic_descriptor* descriptor, size_t index,
                               const btsig_field_descriptor* field) {
    btsig_field_descriptor prefix;
    if (index == 0 || !codec_field_load(descriptor, index - 1, &prefix)) {
        return false;
    }
    return !prefix.wire.array_capacity && !prefix.wire.bit_width && prefix.wire.presence == field->wire.presence &&
           array_prefix_type(prefix.wire.type);
}

static bool array_valid(const btsig_characteristic_descriptor* descriptor, size_t index,
                        const btsig_field_descriptor* field) {
    if (!array_shape_valid(field)) {
        return false;
    }
    if (!field->wire.count_prefixed) {
        // The element count is the remaining value only when the source did not state one count.
        return field->wire.array_minimum == field->wire.array_capacity || index + 1 == descriptor->layout.field_count;
    }
    return array_prefix_valid(descriptor, index, field);
}

// A stated element count has one octet width. Any other array length comes from the value.
static bool measure_array(const btsig_characteristic_descriptor* descriptor, size_t index,
                          const btsig_field_descriptor* field, MeasuredWire* measured) {
    if (!array_valid(descriptor, index, field)) {
        return false;
    }
    if (field->wire.count_prefixed != 0 || field->wire.array_minimum != field->wire.array_capacity) {
        measured->arrays = true;
        return true;
    }
    const size_t width = btsig_wire_width(field->wire.type);
    if (width == 0 || field->wire.array_capacity > SIZE_MAX / width) {
        return false;
    }
    const size_t field_width = width * field->wire.array_capacity;
    if (field->wire.presence != BTSIG_PRESENT_ALWAYS) {
        measured->optional = true;
        return true;
    }
    if (measured->fixed_octets > SIZE_MAX - field_width) {
        return false;
    }
    measured->fixed_octets += field_width;
    return true;
}

static bool measure_bits(const MeasuredWire* measured, size_t bits, size_t* packed_bits) {
    if (measured->utf8_tail || measured->uuid_tail) {
        return false;
    }
    *packed_bits += bits;
    return true;
}

static bool measure_utf8(const btsig_characteristic_descriptor* descriptor, size_t index,
                         const btsig_field_descriptor* field, MeasuredWire* measured) {
    // The UTF-8 value is the remaining octets, so it has to be the last field.
    if (measured->bit_packed || measured->utf8_tail || index + 1 != descriptor->layout.field_count ||
        field->wire.utf8_capacity == 0) {
        return false;
    }
    measured->utf8_tail = true;
    measured->utf8_capacity = field->wire.utf8_capacity;
    return true;
}

static bool measure_uuid(const btsig_characteristic_descriptor* descriptor, size_t index, MeasuredWire* measured) {
    // The UUID is the remaining octets, so it has to be the last field.
    if (measured->bit_packed || index + 1 != descriptor->layout.field_count) {
        return false;
    }
    measured->uuid_tail = true;
    return true;
}

static bool measure_scalar(const btsig_field_descriptor* field, MeasuredWire* measured) {
    const size_t field_width = btsig_wire_width(field->wire.type);
    if (field_width == 0 || measured->fixed_octets > SIZE_MAX - field_width) {
        return false;
    }
    if (field->wire.presence != BTSIG_PRESENT_ALWAYS || field->presence_codes != 0) {
        measured->optional = true;
        return true;
    }
    measured->fixed_octets += field_width;
    return true;
}

static bool measure_field(const btsig_characteristic_descriptor* descriptor, size_t index,
                          const btsig_field_descriptor* field, MeasuredWire* measured, size_t* packed_bits) {
    const size_t bits = btsig_wire_bit_width(field->wire.type);
    if (field->wire.array_capacity) {
        return measure_array(descriptor, index, field, measured);
    }
    if (bits != 0) {
        measured->bit_packed = true;
        return measure_bits(measured, bits, packed_bits);
    }
    if (*packed_bits % BTSIG_WIRE_BITS_PER_OCTET != 0) {
        return false;
    }
    if (field->wire.type == BTSIG_WIRE_UTF8) {
        return measure_utf8(descriptor, index, field, measured);
    }
    if (field->wire.type == BTSIG_WIRE_GATT_UUID) {
        return measure_uuid(descriptor, index, measured);
    }
    return measure_scalar(field, measured);
}

bool codec_resolve_attached(const btsig_field_descriptor* field, const btsig_context* context,
                            btsig_field_descriptor* resolved) {
    btsig_field_descriptor attached = {0};
    // Callers pass the same object as `field` and `resolved`. Snapshot GATT-local members first.
    const uint16_t member_offset = field->member.offset;
    const btsig_text_ref text = field->text;
    const uint8_t presence = field->wire.presence;
    const uint16_t presence_codes = field->presence_codes;
    if (field->wire.type != BTSIG_WIRE_ATTACHED) {
        *resolved = *field;
        return true;
    }
    if (context == NULL || context->attached == NULL || context->attached->layout.field_count != 1) {
        return false;
    }
    if (!codec_field_load(context->attached, 0, &attached) || attached.wire.bit_width != 0 ||
        attached.wire.array_capacity != 0 || attached.wire.type == BTSIG_WIRE_UTF8 ||
        attached.wire.type == BTSIG_WIRE_GATT_UUID || attached.wire.type == BTSIG_WIRE_ATTACHED) {
        return false;
    }
    *resolved = attached;
    resolved->member.kind = BTSIG_VALUE_SCALAR;
    resolved->member.offset = member_offset;
    resolved->text = text;
    resolved->wire.presence = presence;
    resolved->presence_codes = presence_codes;
    resolved->scalar_kind = attached.member.kind;
    resolved->from_attached = 1;
    // GSS 4.1 and ESS Table 3.11 give type, units, and M/d/b, not characteristic sentinels.
    resolved->limits.sentinels.offset = 0;
    resolved->limits.sentinels.count = 0;
    return btsig_wire_width(resolved->wire.type) != 0 || resolved->wire.type == BTSIG_WIRE_UINT128;
}

static bool measure_one_row(const btsig_characteristic_descriptor* descriptor, const btsig_context* context,
                            size_t index, MeasuredWire* measured, size_t* packed_bits, uint64_t* occupied) {
    btsig_field_descriptor field;
    if (!codec_field_load(descriptor, index, &field)) {
        return false;
    }
    if (!optional_attached(&field) && !codec_resolve_attached(&field, context, &field)) {
        return false;
    }
    if (field.wire.presence != BTSIG_PRESENT_ALWAYS && field.presence_codes == 0 &&
        !gate_valid(descriptor, index, &field)) {
        return false;
    }
    if (optional_attached(&field)) {
        measured->optional = true;
        return true;
    }
    if (field.wire.bit_width != 0) {
        return codec_slice_valid(descriptor, index, occupied);
    }
    *occupied = field.limits.flag_mask;
    return measure_field(descriptor, index, &field, measured, packed_bits);
}

static bool measure_rows(const btsig_characteristic_descriptor* descriptor, const btsig_context* context,
                         MeasuredWire* measured, size_t* packed_bits) {
    uint64_t occupied = 0;
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        if (!measure_one_row(descriptor, context, index, measured, packed_bits, &occupied)) {
            return false;
        }
    }
    return true;
}

static bool measure_complete(MeasuredWire* measured, size_t packed_bits) {
    if ((measured->optional || measured->arrays) &&
        (measured->bit_packed || measured->utf8_tail || measured->uuid_tail)) {
        return false;
    }
    if (!measured->bit_packed) {
        return true;
    }
    if (packed_bits == 0 || packed_bits % BTSIG_WIRE_BITS_PER_OCTET != 0) {
        return false;
    }
    measured->fixed_octets += packed_bits / BTSIG_WIRE_BITS_PER_OCTET;
    return true;
}

btsig_error codec_measure_wire(const btsig_characteristic_descriptor* descriptor, const btsig_context* context,
                               MeasuredWire* measured) {
    *measured = (MeasuredWire){0};
    measured->context = context;
    const btsig_error invalid = codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    if (descriptor->layout.field_count != 0 && descriptor->tables.fields == NULL) {
        return invalid;
    }
    size_t packed_bits = 0;
    if (!measure_rows(descriptor, context, measured, &packed_bits) || !measure_complete(measured, packed_bits)) {
        return invalid;
    }
    return codec_make_error(BTSIG_OK, NULL, (btsig_bytes){0});
}
