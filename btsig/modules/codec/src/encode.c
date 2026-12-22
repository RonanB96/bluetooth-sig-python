#include "btsig/wire/subbyte.h"
#include "btsig/wire/word.h"

#include <string.h>

#include "internal.h"
#include "real.h"

typedef struct EncodeCursor {
    size_t octet;
    size_t bit;
    // Raw word of the leading field as it is written, which gates the optional rows.
    int64_t leading;
    int64_t previous;
} EncodeCursor;

typedef struct EncodeInput {
    const btsig_characteristic_descriptor* descriptor;
    const uint8_t* base;
    const CodecSink* sink;
    const MeasuredWire* measured;
    const btsig_context* context;
    btsig_status status;
    bool* wrote_sentinel;
} EncodeInput;

static btsig_error load_raw(const uint8_t* base, const btsig_field_descriptor* field, int64_t* raw) {
    if (field->member.kind == BTSIG_VALUE_SCALAR) {
        return codec_load_scalar(base, field, raw);
    }
    if (btsig_wire_is_real(field->wire.type)) {
        double member = 0.0;
        memcpy(&member, base + field->member.offset, sizeof member);
        return btsig_wire_encode_real(field->wire.type, member, raw);
    }
    if (field->member.kind == BTSIG_VALUE_DOUBLE) {
        double member = 0.0;
        memcpy(&member, base + field->member.offset, sizeof member);
        return codec_raw_from_scaled(member, field, raw);
    }
    return codec_load_integer(base + field->member.offset, field->member.kind, raw);
}

// Fold the slice rows that follow a flags word into its raw value.
static btsig_error merge_slices(const EncodeInput* in, size_t index, int64_t* raw) {
    for (size_t next = index + 1U; next < in->descriptor->layout.field_count; ++next) {
        btsig_field_descriptor slice;
        if (!codec_field_load(in->descriptor, next, &slice)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, codec_sink_bytes(in->sink));
        }
        if (slice.wire.bit_width == 0) {
            break;
        }
        const FieldRefs refs = codec_field_refs(in->descriptor, &slice);
        if (!codec_member_fits(&slice, in->descriptor->layout.size) ||
            (slice.limits.allowed.count != 0 && refs.allowed == NULL)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs.name, codec_sink_bytes(in->sink));
        }
        int64_t part = 0;
        const btsig_error loaded = codec_load_integer(in->base + slice.member.offset, slice.member.kind, &part);
        if (loaded.status != BTSIG_OK) {
            return codec_annotate(loaded, refs.name, codec_sink_bytes(in->sink));
        }
        if (part < 0 || (uint64_t)part > btsig_wire_low_mask(slice.wire.bit_width) ||
            !codec_value_accepted(part, &slice, refs.allowed)) {
            return codec_make_error(BTSIG_OUT_OF_RANGE, refs.name, codec_sink_bytes(in->sink));
        }
        *raw |= (int64_t)((uint64_t)part << slice.wire.bit_offset);
    }
    return codec_accept(codec_sink_bytes(in->sink));
}

static btsig_error write_raw(const EncodeInput* in, const EncodeCursor* cursor, size_t bits, size_t width,
                             int64_t raw) {
    if (!in->sink->write) {
        return codec_accept(codec_sink_bytes(in->sink));
    }
    if (bits == 0) {
        return btsig_wire_write(in->sink->out == NULL ? NULL : in->sink->out + cursor->octet, width, raw);
    }
    return btsig_wire_write_bits(in->sink->out, in->measured->fixed_octets, cursor->bit, bits, raw);
}

static btsig_error encode_uint128(const EncodeInput* in, const btsig_field_descriptor* field, const FieldRefs* refs,
                                  EncodeCursor* cursor) {
    const btsig_bytes buffer = codec_sink_bytes(in->sink);
    if (cursor->octet > in->sink->size || BTSIG_UINT128_OCTETS > in->sink->size - cursor->octet) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, refs->name, buffer);
    }
    btsig_uint128 stored;
    const btsig_error loaded = codec_load_uint128(in->base, field, stored);
    if (loaded.status != BTSIG_OK) {
        return codec_annotate(loaded, refs->name, buffer);
    }
    if (in->sink->write) {
        const btsig_error written =
            btsig_wire_write_uint128(in->sink->out + cursor->octet, in->sink->size - cursor->octet, stored);
        if (written.status != BTSIG_OK) {
            return codec_annotate(written, refs->name, buffer);
        }
    }
    cursor->octet += BTSIG_UINT128_OCTETS;
    cursor->bit = cursor->octet * BTSIG_WIRE_BITS_PER_OCTET;
    return codec_accept(buffer);
}

static btsig_error write_scalar_raw(const EncodeInput* in, const btsig_field_descriptor* field, const FieldRefs* refs,
                                    EncodeCursor* cursor, size_t index, int64_t raw, bool wire_pattern) {
    const btsig_bytes buffer = codec_sink_bytes(in->sink);
    const size_t bits = btsig_wire_bit_width(field->wire.type);
    const size_t width = bits == 0 ? btsig_wire_width(field->wire.type) : 0;
    if (index == 0) {
        cursor->leading = raw;
    }
    cursor->previous = raw;
    if (bits == 0 && (cursor->octet > in->sink->size || width > in->sink->size - cursor->octet)) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, refs->name, buffer);
    }
    // A declared sentinel is a wire pattern. Numeric signed-magnitude encode still uses the measurement writer,
    // which rejects 0x80000000.
    const btsig_error written =
        !wire_pattern && field->wire.type == BTSIG_WIRE_SIGNED_MAGNITUDE32 && in->sink->write
            ? btsig_wire_write_signed_magnitude32(in->sink->out == NULL ? NULL : in->sink->out + cursor->octet,
                                                  in->sink->size - cursor->octet, raw)
            : write_raw(in, cursor, bits, width, raw);
    if (written.status != BTSIG_OK) {
        return codec_annotate(written, refs->name, buffer);
    }
    if (bits == 0) {
        cursor->octet += width;
        cursor->bit = cursor->octet * BTSIG_WIRE_BITS_PER_OCTET;
    } else {
        cursor->bit += bits;
        cursor->octet = cursor->bit / BTSIG_WIRE_BITS_PER_OCTET;
    }
    return codec_accept(codec_sink_bytes(in->sink));
}

static const btsig_sentinel* declared_sentinel(const EncodeInput* in, const btsig_field_descriptor* field,
                                               const FieldRefs* refs) {
    btsig_sentinel_meaning meaning = BTSIG_SENTINEL_NOT_KNOWN;
    if (in->status == BTSIG_OK || !codec_status_to_sentinel_meaning(in->status, &meaning)) {
        return NULL;
    }
    return codec_find_sentinel_by_meaning(refs->sentinels, field->limits.sentinels.count, meaning);
}

static bool member_is_sentinel_raw(const uint8_t* base, const btsig_field_descriptor* field, int64_t sentinel_raw) {
    int64_t raw = 0;
    const btsig_error loaded = load_raw(base, field, &raw);
    return loaded.status == BTSIG_OK && raw == sentinel_raw;
}

static bool stamp_declared_sentinel(const EncodeInput* in, const btsig_field_descriptor* field,
                                    const btsig_sentinel* sentinel) {
    btsig_sentinel_meaning meaning = BTSIG_SENTINEL_NOT_KNOWN;
    if (sentinel == NULL) {
        return false;
    }
    if (in->base == NULL || member_is_sentinel_raw(in->base, field, sentinel->raw_value)) {
        return true;
    }
    return codec_status_to_sentinel_meaning(in->status, &meaning) &&
           codec_sentinel_meaning_unique(in->descriptor, meaning);
}

static bool codec_has_multiple_encoded_fields(const btsig_characteristic_descriptor* descriptor) {
    size_t count = 0;
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        btsig_field_descriptor field;
        if (!codec_field_load(descriptor, index, &field) || field.wire.bit_width != 0) {
            continue;
        }
        ++count;
        if (count > 1U) {
            return true;
        }
    }
    return false;
}

static bool encode_rejects_own_sentinel_raw(const EncodeInput* in) {
    /* Single-field sentinel schemas must use encode_sentinel. Compound schemas that share one
     * meaning still encode mixed unknown/known fields on the measurement path. */
    return in->status == BTSIG_OK && !codec_sentinel_encode_needs_value(in->descriptor) &&
           !codec_has_multiple_encoded_fields(in->descriptor);
}

static btsig_error encode_scalar(const EncodeInput* in, size_t index, const btsig_field_descriptor* field,
                                 const FieldRefs* refs, EncodeCursor* cursor) {
    const btsig_bytes buffer = codec_sink_bytes(in->sink);
    const btsig_sentinel* sentinel = declared_sentinel(in, field, refs);
    if (stamp_declared_sentinel(in, field, sentinel)) {
        if (in->wrote_sentinel != NULL) {
            *in->wrote_sentinel = true;
        }
        return write_scalar_raw(in, field, refs, cursor, index, sentinel->raw_value, true);
    }
    if (field->wire.type == BTSIG_WIRE_UINT128) {
        if (in->base == NULL) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, buffer);
        }
        return encode_uint128(in, field, refs, cursor);
    }
    if (in->base == NULL) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, buffer);
    }
    int64_t raw = 0;
    const btsig_error loaded = load_raw(in->base, field, &raw);
    if (loaded.status != BTSIG_OK) {
        return codec_annotate(loaded, refs->name, buffer);
    }
    const bool own_sentinel = codec_find_sentinel(refs->sentinels, field->limits.sentinels.count, raw) != NULL;
    if (own_sentinel && encode_rejects_own_sentinel_raw(in)) {
        return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, buffer);
    }
    if (!own_sentinel && !codec_value_accepted(raw, field, refs->allowed)) {
        return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, buffer);
    }
    const btsig_error merged = merge_slices(in, index, &raw);
    if (merged.status != BTSIG_OK) {
        return merged;
    }
    return write_scalar_raw(in, field, refs, cursor, index, raw, own_sentinel);
}

static btsig_error schema_declares_status(const btsig_characteristic_descriptor* descriptor, btsig_status status,
                                          btsig_bytes buffer) {
    btsig_sentinel_meaning meaning = BTSIG_SENTINEL_NOT_KNOWN;
    if (status == BTSIG_OK) {
        return codec_accept(buffer);
    }
    if (!codec_status_to_sentinel_meaning(status, &meaning)) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
    }
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        btsig_field_descriptor field;
        if (!codec_field_load(descriptor, index, &field)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
        }
        const FieldRefs refs = codec_field_refs(descriptor, &field);
        if (field.limits.sentinels.count != 0 && refs.sentinels == NULL) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs.name, buffer);
        }
        if (codec_find_sentinel_by_meaning(refs.sentinels, field.limits.sentinels.count, meaning) != NULL) {
            return codec_accept(buffer);
        }
    }
    return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
}

static bool encode_refs_usable(const btsig_characteristic_descriptor* descriptor, const btsig_field_descriptor* field,
                               const FieldRefs* refs) {
    return codec_member_fits(field, descriptor->layout.size) &&
           (field->limits.sentinels.count == 0 || refs->sentinels != NULL) &&
           (field->limits.allowed.count == 0 || refs->allowed != NULL);
}

static btsig_error encode_field(const EncodeInput* in, size_t index, const btsig_field_descriptor* field,
                                const FieldRefs* refs, EncodeCursor* cursor) {
    const btsig_bytes buffer = codec_sink_bytes(in->sink);
    if (field->wire.array_capacity) {
        if (in->base == NULL) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, buffer);
        }
        return codec_encode_array(in->base, in->sink, field, refs, cursor->previous, &cursor->octet);
    }
    if (field->wire.type == BTSIG_WIRE_UTF8 || field->wire.type == BTSIG_WIRE_GATT_UUID) {
        if (in->base == NULL) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, buffer);
        }
        return codec_encode_tail(in->base, in->sink, field, refs, &cursor->octet);
    }
    return encode_scalar(in, index, field, refs, cursor);
}

static btsig_error finish_encode(const MeasuredWire* measured, const EncodeCursor* cursor, btsig_status status,
                                 bool wrote_sentinel, const CodecSink* sink, size_t* produced) {
    const btsig_bytes buffer = codec_sink_bytes(sink);
    size_t octet = cursor->octet;
    if (measured->bit_packed) {
        if (cursor->bit != measured->fixed_octets * BTSIG_WIRE_BITS_PER_OCTET) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
        }
        octet = measured->fixed_octets;
    }
    if (!measured->utf8_tail && !measured->uuid_tail && !measured->optional && !measured->arrays &&
        octet != measured->fixed_octets) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
    }
    if (status != BTSIG_OK && !wrote_sentinel) {
        return codec_make_error(BTSIG_OUT_OF_RANGE, NULL, buffer);
    }
    *produced = octet;
    return codec_make_error(BTSIG_OK, NULL, (btsig_bytes){sink->out, octet});
}

btsig_error codec_encode_fields(const btsig_characteristic_descriptor* descriptor, btsig_status status,
                                const uint8_t* base, const CodecSink* sink, const MeasuredWire* measured,
                                size_t* produced) {
    bool wrote_sentinel = false;
    const EncodeInput in = {descriptor, base, sink, measured, measured->context, status, &wrote_sentinel};
    const btsig_bytes buffer = codec_sink_bytes(sink);
    EncodeCursor cursor = {0};
    const btsig_error declared = schema_declares_status(descriptor, status, buffer);
    if (declared.status != BTSIG_OK) {
        return declared;
    }
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        btsig_field_descriptor field;
        if (!codec_field_load(descriptor, index, &field)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
        }
        if (field.wire.bit_width != 0 || !codec_row_present(&field, cursor.leading)) {
            continue;
        }
        if (!codec_resolve_attached(&field, measured->context, &field)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
        }
        const btsig_characteristic_descriptor* owner =
            field.from_attached != 0 && measured->context != NULL ? measured->context->attached : descriptor;
        const FieldRefs refs = codec_field_refs(owner, &field);
        if (!encode_refs_usable(descriptor, &field, &refs)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs.name, buffer);
        }
        const btsig_error step = encode_field(&in, index, &field, &refs, &cursor);
        if (step.status != BTSIG_OK) {
            return step;
        }
    }
    return finish_encode(measured, &cursor, status, wrote_sentinel, sink, produced);
}
