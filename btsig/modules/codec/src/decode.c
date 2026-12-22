#include "btsig/types/scalar.h"
#include "btsig/wire/subbyte.h"
#include "btsig/wire/word.h"

#include <string.h>

#include "internal.h"
#include "real.h"

typedef struct DecodeCursor {
    size_t octet;
    size_t bit;
    int64_t word;
    bool have_word;
    // Raw word of the leading field, which gates the optional rows.
    int64_t leading;
} DecodeCursor;

typedef struct DecodeInput {
    const btsig_characteristic_descriptor* descriptor;
    const btsig_context* context;
    btsig_bytes bytes;
    uint8_t* output;
} DecodeInput;

static btsig_error read_raw(btsig_bytes input, const DecodeCursor* cursor, size_t bits, uint8_t wire, int64_t* raw) {
    if (bits == 0) {
        const size_t width = btsig_wire_width(wire);
        return btsig_wire_read(input.data == NULL ? NULL : input.data + cursor->octet, width, wire, raw);
    }
    return btsig_wire_read_bits(input.data, input.size, cursor->bit, bits, raw);
}

static bool refs_usable(const btsig_characteristic_descriptor* descriptor, const btsig_field_descriptor* field,
                        const FieldRefs* refs) {
    return codec_member_fits(field, descriptor->layout.size) &&
           (field->limits.sentinels.count == 0 || refs->sentinels != NULL) &&
           (field->limits.allowed.count == 0 || refs->allowed != NULL);
}

static btsig_error decode_slice(const DecodeInput* in, const btsig_field_descriptor* field, const FieldRefs* refs,
                                const DecodeCursor* cursor) {
    const int64_t extracted =
        (int64_t)btsig_wire_extract((uint64_t)cursor->word, field->wire.bit_offset, field->wire.bit_width);
    if (!cursor->have_word || !codec_value_accepted(extracted, field, refs->allowed) ||
        (in->output != NULL && !codec_store_member(in->output, field, extracted))) {
        return codec_make_error(cursor->have_word ? BTSIG_OUT_OF_RANGE : BTSIG_INVALID_ARGUMENT, refs->name, in->bytes);
    }
    return codec_accept(in->bytes);
}

// All-RFU Flags words generate a closed [0, 0] domain so encode rejects non-zero bits.
// Core 6.3 Vol 1 Part E 2.4.1: those bits are ignored on receive. Packed RFU scalars
// (for example ESL Address uint1) keep their closed domain on both paths.
static bool rfu_bits_ignored_on_receive(const btsig_field_descriptor* field) {
    if (field->wire.bit_width != 0 || btsig_wire_bit_width(field->wire.type) != 0) {
        return false;
    }
    return field->limits.raw_minimum == 0 && field->limits.raw_maximum == 0 && field->limits.flag_mask == 0 &&
           field->limits.allowed.count == 0;
}

// The value a sentinel or an out-of-domain raw reading stands for, or OK when the raw value is usable.
static btsig_error classify_raw(const DecodeInput* in, const btsig_field_descriptor* field, const FieldRefs* refs,
                                int64_t stored_raw) {
    const btsig_sentinel* sentinel = codec_find_sentinel(refs->sentinels, field->limits.sentinels.count, stored_raw);
    if (sentinel != NULL) {
        return codec_make_error(codec_sentinel_status(sentinel->meaning), refs->name, in->bytes);
    }
    if (codec_value_accepted(stored_raw, field, refs->allowed) || rfu_bits_ignored_on_receive(field)) {
        return codec_accept(in->bytes);
    }
    return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, in->bytes);
}

static btsig_error store_raw(const DecodeInput* in, const btsig_field_descriptor* field, const FieldRefs* refs,
                             int64_t raw) {
    if (btsig_wire_is_real(field->wire.type) && field->member.kind != BTSIG_VALUE_SCALAR) {
        double decoded = 0.0;
        const btsig_error error = btsig_wire_decode_real(field->wire.type, raw, &decoded);
        if (error.status != BTSIG_OK) {
            return codec_annotate(error, refs->name, in->bytes);
        }
        if (in->output != NULL) {
            memcpy(in->output + field->member.offset, &decoded, sizeof decoded);
        }
        return codec_accept(in->bytes);
    }
    if (btsig_wire_is_real(field->wire.type) && field->member.kind == BTSIG_VALUE_SCALAR) {
        double decoded = 0.0;
        const btsig_error error = btsig_wire_decode_real(field->wire.type, raw, &decoded);
        if (error.status != BTSIG_OK) {
            return codec_annotate(error, refs->name, in->bytes);
        }
        if (in->output != NULL) {
            btsig_scalar_value stored = {.kind = BTSIG_VALUE_DOUBLE, .as = {.real = decoded}};
            memcpy(in->output + field->member.offset, &stored, sizeof stored);
        }
        return codec_accept(in->bytes);
    }
    const bool stored = in->output == NULL ? codec_member_storable(field) : codec_store_member(in->output, field, raw);
    return stored ? codec_accept(in->bytes) : codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, in->bytes);
}

static btsig_error decode_uint128(const DecodeInput* in, const btsig_field_descriptor* field, const FieldRefs* refs,
                                  DecodeCursor* cursor) {
    if (cursor->octet > in->bytes.size || BTSIG_UINT128_OCTETS > in->bytes.size - cursor->octet) {
        return codec_make_error(BTSIG_INSUFFICIENT_DATA, refs->name, in->bytes);
    }
    btsig_uint128 stored;
    const btsig_error read =
        btsig_wire_read_uint128(in->bytes.data + cursor->octet, in->bytes.size - cursor->octet, stored);
    if (read.status != BTSIG_OK) {
        return codec_annotate(read, refs->name, in->bytes);
    }
    if (in->output != NULL) {
        const btsig_error stored_error = codec_store_uint128(in->output, field, stored);
        if (stored_error.status != BTSIG_OK) {
            return codec_annotate(stored_error, refs->name, in->bytes);
        }
    } else if (!codec_member_storable(field)) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, in->bytes);
    }
    cursor->octet += BTSIG_UINT128_OCTETS;
    cursor->bit = cursor->octet * BTSIG_WIRE_BITS_PER_OCTET;
    return codec_accept(in->bytes);
}

static void advance_scalar(DecodeCursor* cursor, size_t bits, uint8_t wire) {
    if (bits == 0) {
        cursor->octet += btsig_wire_width(wire);
        cursor->bit = cursor->octet * BTSIG_WIRE_BITS_PER_OCTET;
        return;
    }
    cursor->bit += bits;
    cursor->octet = cursor->bit / BTSIG_WIRE_BITS_PER_OCTET;
}

static btsig_error decode_scalar(const DecodeInput* in, size_t index, const btsig_field_descriptor* field,
                                 const FieldRefs* refs, DecodeCursor* cursor) {
    if (field->wire.type == BTSIG_WIRE_UINT128) {
        return decode_uint128(in, field, refs, cursor);
    }
    const size_t bits = btsig_wire_bit_width(field->wire.type);
    int64_t raw = 0;
    if (bits == 0) {
        const size_t width = btsig_wire_width(field->wire.type);
        if (cursor->octet > in->bytes.size || width > in->bytes.size - cursor->octet) {
            return codec_make_error(BTSIG_INSUFFICIENT_DATA, refs->name, in->bytes);
        }
    }
    const btsig_error read = read_raw(in->bytes, cursor, bits, field->wire.type, &raw);
    if (read.status != BTSIG_OK) {
        return codec_annotate(read, refs->name, in->bytes);
    }
    cursor->word = raw;
    cursor->have_word = true;
    if (index == 0) {
        cursor->leading = raw;
    }
    int64_t stored_raw = 0;
    if (codec_separate_reserved(raw, field, codec_reserved_mask(in->descriptor, index), &stored_raw) != BTSIG_OK) {
        return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, in->bytes);
    }
    const btsig_error classified = classify_raw(in, field, refs, stored_raw);
    // A single-field sentinel is the characteristic result. A compound field sentinel is a schema
    // value of that field, so later fields still decode.
    if (classified.status != BTSIG_OK &&
        !(codec_is_sentinel_status(classified.status) && in->descriptor->layout.field_count > 1U)) {
        return classified;
    }
    const btsig_error stored = store_raw(in, field, refs, stored_raw);
    if (stored.status != BTSIG_OK) {
        return stored;
    }
    advance_scalar(cursor, bits, field->wire.type);
    return classified;
}

static btsig_error decode_field(const DecodeInput* in, size_t index, const btsig_field_descriptor* field,
                                const FieldRefs* refs, DecodeCursor* cursor) {
    if (field->wire.array_capacity) {
        return codec_decode_array(in->bytes, in->output, field, refs, cursor->word, &cursor->octet);
    }
    if (field->wire.bit_width != 0) {
        return decode_slice(in, field, refs, cursor);
    }
    if (field->wire.type == BTSIG_WIRE_UTF8 || field->wire.type == BTSIG_WIRE_GATT_UUID) {
        return codec_decode_tail(in->bytes, in->output, field, refs, &cursor->octet);
    }
    return decode_scalar(in, index, field, refs, cursor);
}

btsig_error codec_decode_fields(const btsig_characteristic_descriptor* descriptor, btsig_bytes input,
                                const MeasuredWire* measured, uint8_t* output) {
    const DecodeInput in = {descriptor, measured->context, input, output};
    DecodeCursor cursor = {0};
    btsig_error sentinel = codec_accept(input);
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        btsig_field_descriptor field;
        if (!codec_field_load(descriptor, index, &field)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, input);
        }
        if (!codec_row_present(&field, cursor.leading)) {
            continue;
        }
        if (!codec_resolve_attached(&field, measured->context, &field)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, input);
        }
        const btsig_characteristic_descriptor* owner =
            field.from_attached != 0 && measured->context != NULL ? measured->context->attached : descriptor;
        const FieldRefs refs = codec_field_refs(owner, &field);
        if (!refs_usable(descriptor, &field, &refs)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs.name, input);
        }
        const btsig_error step = decode_field(&in, index, &field, &refs, &cursor);
        if (codec_is_sentinel_status(step.status) && descriptor->layout.field_count > 1U) {
            if (sentinel.status == BTSIG_OK) {
                sentinel = step;
            }
            continue;
        }
        if (step.status != BTSIG_OK) {
            return step;
        }
    }
    if (measured->bit_packed && cursor.bit != measured->fixed_octets * BTSIG_WIRE_BITS_PER_OCTET) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, input);
    }
    if ((measured->optional || measured->arrays) && cursor.octet != input.size) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, NULL, input);
    }
    return sentinel.status == BTSIG_OK ? codec_accept(input) : sentinel;
}
