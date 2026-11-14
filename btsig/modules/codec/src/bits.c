#include "btsig/wire/subbyte.h"
#include "btsig/wire/word.h"

#include "internal.h"

uint64_t codec_low_mask(uint8_t width) {
    if (width == CODEC_WORD_BITS) {
        return UINT64_MAX;
    }
    return ((uint64_t)1 << width) - 1ULL;
}

int64_t codec_extract_span(int64_t raw, uint8_t offset, uint8_t width) {
    return (int64_t)(((uint64_t)raw >> offset) & codec_low_mask(width));
}

// Slice rows follow the flags word they share, so the mask of a word is the union of the rows after it.
uint64_t codec_reserved_mask(const btsig_characteristic_descriptor* descriptor, size_t index) {
    uint64_t mask = 0;
    for (size_t next = index + 1U; next < descriptor->layout.field_count; ++next) {
        btsig_field_descriptor slice;
        if (!codec_field_load(descriptor, next, &slice) || slice.wire.bit_width == 0) {
            break;
        }
        mask |= codec_low_mask(slice.wire.bit_width) << slice.wire.bit_offset;
    }
    return mask;
}

// Named flag bits stay in `stored`; slices are checked on their own rows.
btsig_status codec_separate_reserved(int64_t raw, const btsig_field_descriptor* field, uint64_t reserved,
                                     int64_t* stored) {
    const uint64_t flag_mask = field->limits.flag_mask;
    if (flag_mask == 0 && reserved == 0) {
        *stored = raw;
        return BTSIG_OK;
    }
    if (raw < 0) {
        return BTSIG_OUT_OF_RANGE;
    }
    const uint64_t bits = (uint64_t)raw;
    if (flag_mask != 0) {
        if ((bits & ~(flag_mask | reserved)) != 0U) {
            return BTSIG_OUT_OF_RANGE;
        }
        *stored = (int64_t)(bits & flag_mask);
        return BTSIG_OK;
    }
    if ((bits & ~reserved) != 0U) {
        return BTSIG_OUT_OF_RANGE;
    }
    *stored = raw;
    return BTSIG_OK;
}

static bool slice_storable(const btsig_field_descriptor* field) {
    uint64_t maximum = 0;
    switch (field->member.kind) {
    case BTSIG_VALUE_UINT8:
        maximum = UINT8_MAX;
        break;
    case BTSIG_VALUE_UINT16:
        maximum = UINT16_MAX;
        break;
    case BTSIG_VALUE_UINT32:
        maximum = UINT32_MAX;
        break;
    case BTSIG_VALUE_UINT64:
        maximum = INT64_MAX;
        break;
    case BTSIG_VALUE_SINT32:
        maximum = INT32_MAX;
        break;
    default:
        return false;
    }
    const btsig_limits_spec* limits = &field->limits;
    return field->wire.type <= BTSIG_WIRE_UINT64 && limits->raw_minimum >= 0 &&
           limits->raw_maximum >= limits->raw_minimum && (uint64_t)limits->raw_maximum <= maximum;
}

static bool parent_holds_slices(const btsig_field_descriptor* parent) {
    const btsig_wire_type type = parent->wire.type;
    if (parent->wire.bit_width != 0 || btsig_wire_bit_width(type) != 0 || parent->limits.flag_mask == 0) {
        return false;
    }
    return type <= BTSIG_WIRE_UINT64 || (type >= BTSIG_WIRE_BOOLEAN8 && type <= BTSIG_WIRE_BOOLEAN32);
}

static bool slice_is_plain(const btsig_field_descriptor* field) {
    return field->scale.coefficient == 1 && field->scale.decimal_exponent == 0 && field->scale.binary_exponent == 0 &&
           field->limits.sentinels.count == 0;
}

static bool slice_domain_fits(const btsig_field_descriptor* field) {
    return slice_storable(field) && field->limits.raw_minimum >= 0 &&
           (uint64_t)field->limits.raw_maximum <= codec_low_mask(field->wire.bit_width);
}

// A slice shares the nearest preceding flags word, adds no octets, and may not overlap another slice.
bool codec_slice_valid(const btsig_characteristic_descriptor* descriptor, size_t index, uint64_t* occupied) {
    btsig_field_descriptor field;
    if (!codec_field_load(descriptor, index, &field)) {
        return false;
    }
    const btsig_wire_spec* slice = &field.wire;
    if (index == 0 || (size_t)slice->bit_offset + slice->bit_width > CODEC_WORD_BITS) {
        return false;
    }
    size_t parent = index - 1U;
    btsig_field_descriptor word;
    while (codec_field_load(descriptor, parent, &word) && word.wire.bit_width != 0 && parent > 0) {
        --parent;
    }
    if (!codec_field_load(descriptor, parent, &word) || !parent_holds_slices(&word)) {
        return false;
    }
    const size_t parent_bits = btsig_wire_width(word.wire.type) * BTSIG_WIRE_BITS_PER_OCTET;
    const uint64_t mask = codec_low_mask(slice->bit_width) << slice->bit_offset;
    if ((size_t)slice->bit_offset + slice->bit_width > parent_bits || (*occupied & mask) != 0 ||
        !slice_domain_fits(&field) || !slice_is_plain(&field)) {
        return false;
    }
    *occupied |= mask;
    return true;
}
