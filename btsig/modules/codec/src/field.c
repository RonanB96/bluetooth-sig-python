#include "btsig/wire/subbyte.h"
#include "btsig/wire/word.h"

#include <stdint.h>

#include "internal.h"

// Octets of concern data per concern, indexed by bit position in btsig_concern.
// Each raw bound and the flags mask are 64-bit values.
#define RANGE_BOUND_OCTETS 8U
#define FLAGS_MASK_OCTETS 8U

static const uint8_t concern_octets[BTSIG_CONCERN_COUNT] = {16, 8, 3, 2, 4, 4, 2, 2, 5, 2};

size_t codec_concern_octets(size_t bit) {
    return bit < BTSIG_CONCERN_COUNT ? concern_octets[bit] : 0;
}

// Little-endian unsigned value of `count` octets (Core Specification 6.3, Volume 1, Part E, Section 2.9).
static uint64_t read_le(const uint8_t* octets, size_t count) {
    uint64_t value = 0;
    for (size_t index = count; index > 0; --index) {
        value = value << BTSIG_WIRE_BITS_PER_OCTET | octets[index - 1U];
    }
    return value;
}

static btsig_table_ref read_table_ref(const uint8_t* octets) {
    return (btsig_table_ref){(uint16_t)read_le(octets, 2), (uint16_t)read_le(octets + 2, 2)};
}

// Every bit pattern of the wire value, or of the slice when the row is one. The generator omits a stored range
// exactly when it equals this domain, so the two must agree.
bool codec_wire_domain(uint8_t type, uint8_t slice_width, int64_t* minimum, int64_t* maximum) {
    *minimum = 0;
    *maximum = 0;
    if (type == BTSIG_WIRE_UTF8 || type == BTSIG_WIRE_GATT_UUID || type == BTSIG_WIRE_UINT128 ||
        type == BTSIG_WIRE_ATTACHED) {
        return true;
    }
    // Indoor Positioning Service 1.0, Sections 3.2 and 3.3. The sign bit is not a numeric -2^31.
    if (type == BTSIG_WIRE_SIGNED_MAGNITUDE32 && slice_width == 0) {
        *minimum = -INT32_MAX;
        *maximum = INT32_MAX;
        return true;
    }
    size_t bits = slice_width;
    if (bits == 0) {
        bits = btsig_wire_bit_width(type);
    }
    if (bits == 0) {
        bits = btsig_wire_width(type) * BTSIG_WIRE_BITS_PER_OCTET;
    }
    if (bits == 0 || bits > BTSIG_WIRE_WORD_BITS) {
        return false;
    }
    if (btsig_wire_is_signed(type) && slice_width == 0) {
        *minimum = -(int64_t)(((uint64_t)1 << (bits - 1U)));
        *maximum = (int64_t)(((uint64_t)1 << (bits - 1U)) - 1U);
        return true;
    }
    // A uint64 maximum does not fit the signed raw value the codec holds.
    *maximum = bits >= BTSIG_WIRE_WORD_BITS ? INT64_MAX : (int64_t)btsig_wire_low_mask((uint8_t)bits);
    return true;
}

// The octets a row's concerns occupy in the concern data table.
static size_t run_octets(uint16_t concerns) {
    size_t total = 0;
    for (size_t bit = 0; bit < BTSIG_CONCERN_COUNT; ++bit) {
        if ((concerns & (1U << bit)) != 0U) {
            total += concern_octets[bit];
        }
    }
    return total;
}

// Store the concern data `at` of one concern in the view.
static void apply_concern(btsig_field_descriptor* view, btsig_concern concern, const uint8_t* at) {
    switch (concern) {
    case BTSIG_CONCERN_RANGE:
        view->limits.raw_minimum = (int64_t)read_le(at, RANGE_BOUND_OCTETS);
        view->limits.raw_maximum = (int64_t)read_le(at + RANGE_BOUND_OCTETS, RANGE_BOUND_OCTETS);
        break;
    case BTSIG_CONCERN_FLAGS_MASK:
        view->limits.flag_mask = read_le(at, FLAGS_MASK_OCTETS);
        break;
    case BTSIG_CONCERN_SCALE:
        view->scale = (btsig_scale_spec){(int8_t)at[0], (int8_t)at[1], (int8_t)at[2]};
        break;
    case BTSIG_CONCERN_UNIT:
        view->unit_uuid = (uint16_t)read_le(at, 2);
        break;
    case BTSIG_CONCERN_SENTINELS:
        view->limits.sentinels = read_table_ref(at);
        break;
    case BTSIG_CONCERN_ALLOWED:
        view->limits.allowed = read_table_ref(at);
        break;
    case BTSIG_CONCERN_UTF8:
        view->wire.utf8_capacity = (uint16_t)read_le(at, 2);
        break;
    case BTSIG_CONCERN_SLICE:
        view->wire.bit_offset = at[0];
        view->wire.bit_width = at[1];
        break;
    case BTSIG_CONCERN_ARRAY:
        view->wire.array_minimum = (uint16_t)read_le(at, 2);
        view->wire.array_capacity = (uint16_t)read_le(at + 2, 2);
        view->wire.count_prefixed = at[4];
        break;
    case BTSIG_CONCERN_PRESENCE_CODES:
        view->presence_codes = (uint16_t)read_le(at, 2);
        break;
    }
}

bool codec_field_load(const btsig_characteristic_descriptor* descriptor, size_t index, btsig_field_descriptor* view) {
    const btsig_tables* tables = &descriptor->tables;
    if (index >= descriptor->layout.field_count || tables->fields == NULL) {
        return false;
    }
    const btsig_field_row* row = &tables->fields[index];
    const uint16_t concerns = row->concerns;
    const size_t octets = run_octets(concerns);
    if ((concerns >> BTSIG_CONCERN_COUNT) != 0U || (concerns != 0U && tables->concern_data == NULL) ||
        (size_t)row->concern_data_offset + octets > descriptor->layout.concern_data_size) {
        return false;
    }
    *view = (btsig_field_descriptor){0};
    view->member.kind = (btsig_value_kind)row->member_kind;
    view->member.offset = row->member_offset;
    view->text.name_offset = row->name_offset;
    view->wire.type = row->wire_type;
    view->wire.presence = row->presence;
    view->rfu = row->rfu;
    view->scale = (btsig_scale_spec){1, 0, 0};
    if (concerns != 0U) {
        const uint8_t* run = tables->concern_data + row->concern_data_offset;
        for (size_t bit = 0; bit < BTSIG_CONCERN_COUNT; ++bit) {
            if ((concerns & (1U << bit)) != 0U) {
                apply_concern(view, (btsig_concern)(1U << bit), run);
                run += concern_octets[bit];
            }
        }
    }
    // The slice width is known only after the loop, and it decides the default range.
    if ((concerns & BTSIG_CONCERN_ARRAY) && view->wire.array_capacity == 0U) {
        return false;
    }
    return (concerns & BTSIG_CONCERN_RANGE) != 0U ||
           codec_wire_domain(row->wire_type, view->wire.bit_width, &view->limits.raw_minimum,
                             &view->limits.raw_maximum);
}
