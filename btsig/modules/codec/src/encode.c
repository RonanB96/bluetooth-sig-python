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
} EncodeInput;

static btsig_error load_raw(const uint8_t* base, const btsig_field_descriptor* field, int64_t* raw) {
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

static btsig_error encode_scalar(const EncodeInput* in, size_t index, const btsig_field_descriptor* field,
                                 const FieldRefs* refs, EncodeCursor* cursor) {
    const btsig_bytes buffer = codec_sink_bytes(in->sink);
    if (field->wire.type == BTSIG_WIRE_UINT128) {
        return encode_uint128(in, field, refs, cursor);
    }
    const size_t bits = btsig_wire_bit_width(field->wire.type);
    const size_t width = bits == 0 ? btsig_wire_width(field->wire.type) : 0;
    int64_t raw = 0;
    const btsig_error loaded = load_raw(in->base, field, &raw);
    if (loaded.status != BTSIG_OK) {
        return codec_annotate(loaded, refs->name, buffer);
    }
    if (!codec_value_accepted(raw, field, refs->allowed)) {
        return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, buffer);
    }
    const btsig_error merged = merge_slices(in, index, &raw);
    if (merged.status != BTSIG_OK) {
        return merged;
    }
    if (index == 0) {
        cursor->leading = raw;
    }
    cursor->previous = raw;
    if (bits == 0 && (cursor->octet > in->sink->size || width > in->sink->size - cursor->octet)) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, refs->name, buffer);
    }
    const btsig_error written =
        field->wire.type == BTSIG_WIRE_SIGNED_MAGNITUDE32 && in->sink->write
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

btsig_error codec_encode_fields(const btsig_characteristic_descriptor* descriptor, const uint8_t* base,
                                const CodecSink* sink, const MeasuredWire* measured, size_t* produced) {
    const EncodeInput in = {descriptor, base, sink, measured};
    const btsig_bytes buffer = codec_sink_bytes(sink);
    EncodeCursor cursor = {0};
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        btsig_field_descriptor field;
        if (!codec_field_load(descriptor, index, &field)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
        }
        const FieldRefs refs = codec_field_refs(descriptor, &field);
        if (!codec_member_fits(&field, descriptor->layout.size) ||
            (field.limits.allowed.count != 0 && refs.allowed == NULL)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs.name, buffer);
        }
        if (field.wire.bit_width != 0 || !codec_present(field.wire.presence, cursor.leading)) {
            continue;
        }
        btsig_error step;
        if (field.wire.array_capacity) {
            step = codec_encode_array(base, sink, &field, &refs, cursor.previous, &cursor.octet);
        } else if (field.wire.type == BTSIG_WIRE_UTF8 || field.wire.type == BTSIG_WIRE_GATT_UUID) {
            step = codec_encode_tail(base, sink, &field, &refs, &cursor.octet);
        } else {
            step = encode_scalar(&in, index, &field, &refs, &cursor);
        }
        if (step.status != BTSIG_OK) {
            return step;
        }
    }
    if (measured->bit_packed) {
        if (cursor.bit != measured->fixed_octets * BTSIG_WIRE_BITS_PER_OCTET) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
        }
        cursor.octet = measured->fixed_octets;
    }
    if (!measured->utf8_tail && !measured->uuid_tail && !measured->optional && !measured->arrays &&
        cursor.octet != measured->fixed_octets) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
    }
    *produced = cursor.octet;
    return codec_make_error(BTSIG_OK, NULL, (btsig_bytes){sink->out, cursor.octet});
}
