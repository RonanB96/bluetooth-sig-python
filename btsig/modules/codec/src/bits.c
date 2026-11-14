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
    for (size_t next = index + 1U; next < descriptor->field_count; ++next) {
        const btsig_field_descriptor* field = &descriptor->fields[next];
        if (field->bit_width == 0) {
            break;
        }
        mask |= codec_low_mask(field->bit_width) << field->bit_offset;
    }
    return mask;
}

// Named flag bits stay in `stored`; slices are checked on their own rows.
btsig_status codec_separate_reserved(int64_t raw, const btsig_field_descriptor* field, uint64_t reserved,
                                     int64_t* stored) {
    if (field->flag_mask == 0 && reserved == 0) {
        *stored = raw;
        return BTSIG_OK;
    }
    if (raw < 0) {
        return BTSIG_OUT_OF_RANGE;
    }
    const uint64_t bits = (uint64_t)raw;
    if (field->flag_mask != 0) {
        if ((bits & ~(field->flag_mask | reserved)) != 0U) {
            return BTSIG_OUT_OF_RANGE;
        }
        *stored = (int64_t)(bits & field->flag_mask);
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
    switch (field->value_kind) {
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
    return field->wire <= BTSIG_WIRE_UINT64 && field->raw_minimum >= 0 && field->raw_maximum >= field->raw_minimum &&
           (uint64_t)field->raw_maximum <= maximum;
}

static bool parent_holds_slices(const btsig_field_descriptor* parent) {
    if (parent->bit_width != 0 || btsig_wire_bit_width(parent->wire) != 0 || parent->flag_mask == 0) {
        return false;
    }
    return parent->wire <= BTSIG_WIRE_UINT64 ||
           (parent->wire >= BTSIG_WIRE_BOOLEAN8 && parent->wire <= BTSIG_WIRE_BOOLEAN32);
}

static bool slice_is_plain(const btsig_field_descriptor* field) {
    return field->coefficient == 1 && field->decimal_exponent == 0 && field->binary_exponent == 0 &&
           field->sentinel_count == 0;
}

static bool slice_domain_fits(const btsig_field_descriptor* field) {
    return slice_storable(field) && field->raw_minimum >= 0 &&
           (uint64_t)field->raw_maximum <= codec_low_mask(field->bit_width);
}

// A slice shares the nearest preceding flags word, adds no octets, and may not overlap another slice.
bool codec_slice_valid(const btsig_characteristic_descriptor* descriptor, size_t index, uint64_t* occupied) {
    const btsig_field_descriptor* field = &descriptor->fields[index];
    if (index == 0 || (size_t)field->bit_offset + field->bit_width > CODEC_WORD_BITS) {
        return false;
    }
    size_t parent = index - 1U;
    while (parent > 0 && descriptor->fields[parent].bit_width != 0) {
        --parent;
    }
    const btsig_field_descriptor* word = &descriptor->fields[parent];
    if (!parent_holds_slices(word)) {
        return false;
    }
    const size_t parent_bits = btsig_wire_width(word->wire) * BTSIG_WIRE_BITS_PER_OCTET;
    const uint64_t mask = codec_low_mask(field->bit_width) << field->bit_offset;
    if ((size_t)field->bit_offset + field->bit_width > parent_bits || (*occupied & mask) != 0 ||
        !slice_domain_fits(field) || !slice_is_plain(field)) {
        return false;
    }
    *occupied |= mask;
    return true;
}
