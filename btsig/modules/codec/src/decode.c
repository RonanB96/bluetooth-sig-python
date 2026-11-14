#include "btsig/types/uuid.h"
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
    btsig_bytes bytes;
    uint8_t* output;
} DecodeInput;

static btsig_error accepted(btsig_bytes input) {
    return codec_make_error(BTSIG_OK, NULL, input);
}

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
    const int64_t extracted = codec_extract_span(cursor->word, field->wire.bit_offset, field->wire.bit_width);
    if (!cursor->have_word || !codec_value_accepted(extracted, field, refs->allowed) ||
        (in->output != NULL && !codec_store_member(in->output, field, extracted))) {
        return codec_make_error(cursor->have_word ? BTSIG_OUT_OF_RANGE : BTSIG_INVALID_ARGUMENT, refs->name, in->bytes);
    }
    return accepted(in->bytes);
}

static btsig_error decode_utf8(const DecodeInput* in, const btsig_field_descriptor* field, DecodeCursor* cursor) {
    if (in->output != NULL) {
        const size_t tail = in->bytes.size - cursor->octet;
        if (tail != 0) {
            memcpy(in->output + field->member.offset + sizeof(uint16_t), in->bytes.data + cursor->octet, tail);
        }
        const uint16_t length = (uint16_t)tail;
        memcpy(in->output + field->member.offset, &length, sizeof length);
    }
    cursor->octet = in->bytes.size;
    return accepted(in->bytes);
}

static btsig_error decode_uuid(const DecodeInput* in, const btsig_field_descriptor* field, const FieldRefs* refs,
                               DecodeCursor* cursor) {
    const size_t tail = in->bytes.size - cursor->octet;
    if (tail != BTSIG_UUID16_OCTETS && tail != BTSIG_UUID128_OCTETS) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, refs->name, in->bytes);
    }
    if (in->output != NULL) {
        const uint8_t* octets = in->bytes.data + cursor->octet;
        btsig_uuid uuid;
        memset(&uuid, 0, sizeof uuid);
        if (tail == BTSIG_UUID16_OCTETS) {
            uuid.kind = BTSIG_UUID_KIND_16;
            uuid.as.u16 = btsig_uuid16_read(octets);
        } else {
            uuid.kind = BTSIG_UUID_KIND_128;
            memcpy(uuid.as.u128, octets, BTSIG_UUID128_OCTETS);
        }
        memcpy(in->output + field->member.offset, &uuid, sizeof uuid);
    }
    cursor->octet = in->bytes.size;
    return accepted(in->bytes);
}

// The value a sentinel or an out-of-domain raw reading stands for, or OK when the raw value is usable.
static btsig_error classify_raw(const DecodeInput* in, const btsig_field_descriptor* field, const FieldRefs* refs,
                                int64_t stored_raw) {
    const btsig_sentinel* sentinel = codec_find_sentinel(refs->sentinels, field->limits.sentinels.count, stored_raw);
    if (sentinel != NULL) {
        return codec_make_error(codec_sentinel_status(sentinel->meaning), refs->name, in->bytes);
    }
    if (!codec_value_accepted(stored_raw, field, refs->allowed)) {
        return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, in->bytes);
    }
    return accepted(in->bytes);
}

static btsig_error store_raw(const DecodeInput* in, const btsig_field_descriptor* field, const FieldRefs* refs,
                             int64_t raw) {
    if (btsig_wire_is_real(field->wire.type)) {
        double decoded = 0.0;
        const btsig_error error = btsig_wire_decode_real(field->wire.type, raw, &decoded);
        if (error.status != BTSIG_OK) {
            return codec_annotate(error, refs->name, in->bytes);
        }
        if (in->output != NULL) {
            memcpy(in->output + field->member.offset, &decoded, sizeof decoded);
        }
        return accepted(in->bytes);
    }
    const bool stored = in->output == NULL ? codec_member_storable(field) : codec_store_member(in->output, field, raw);
    return stored ? accepted(in->bytes) : codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, in->bytes);
}

static btsig_error decode_scalar(const DecodeInput* in, size_t index, const btsig_field_descriptor* field,
                                 const FieldRefs* refs, DecodeCursor* cursor) {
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
    if (classified.status != BTSIG_OK) {
        return classified;
    }
    const btsig_error stored = store_raw(in, field, refs, stored_raw);
    if (stored.status != BTSIG_OK) {
        return stored;
    }
    if (bits == 0) {
        cursor->octet += btsig_wire_width(field->wire.type);
    } else {
        cursor->bit += bits;
    }
    return accepted(in->bytes);
}

static btsig_error decode_field(const DecodeInput* in, size_t index, const btsig_field_descriptor* field,
                                const FieldRefs* refs, DecodeCursor* cursor) {
    if (field->wire.bit_width != 0) {
        return decode_slice(in, field, refs, cursor);
    }
    if (field->wire.type == BTSIG_WIRE_UTF8) {
        return decode_utf8(in, field, cursor);
    }
    if (field->wire.type == BTSIG_WIRE_GATT_UUID) {
        return decode_uuid(in, field, refs, cursor);
    }
    return decode_scalar(in, index, field, refs, cursor);
}

btsig_error codec_decode_fields(const btsig_characteristic_descriptor* descriptor, btsig_bytes input,
                                const MeasuredWire* measured, uint8_t* output) {
    const DecodeInput in = {descriptor, input, output};
    DecodeCursor cursor = {0};
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        btsig_field_descriptor field;
        if (!codec_field_load(descriptor, index, &field)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, input);
        }
        const FieldRefs refs = codec_field_refs(descriptor, &field);
        if (!refs_usable(descriptor, &field, &refs)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs.name, input);
        }
        if (!codec_present(field.wire.presence, cursor.leading)) {
            continue;
        }
        const btsig_error step = decode_field(&in, index, &field, &refs, &cursor);
        if (step.status != BTSIG_OK) {
            return step;
        }
    }
    if (measured->bit_packed && cursor.bit != measured->fixed_octets * BTSIG_WIRE_BITS_PER_OCTET) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, input);
    }
    if (measured->optional && cursor.octet != input.size) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, NULL, input);
    }
    return accepted(input);
}
