#include "btsig/types/uuid.h"

#include <string.h>

#include "internal.h"

static btsig_error decode_utf8(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field, size_t* octet) {
    if (output != NULL) {
        const size_t tail = input.size - *octet;
        if (tail != 0) {
            memcpy(output + field->member.offset + sizeof(uint16_t), input.data + *octet, tail);
        }
        const uint16_t length = (uint16_t)tail;
        memcpy(output + field->member.offset, &length, sizeof length);
    }
    *octet = input.size;
    return codec_accept(input);
}

static btsig_error decode_uuid(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                               const FieldRefs* refs, size_t* octet) {
    const size_t tail = input.size - *octet;
    if (tail != BTSIG_UUID16_OCTETS && tail != BTSIG_UUID128_OCTETS) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, refs->name, input);
    }
    if (output != NULL) {
        const uint8_t* octets = input.data + *octet;
        btsig_uuid uuid;
        memset(&uuid, 0, sizeof uuid);
        if (tail == BTSIG_UUID16_OCTETS) {
            uuid.kind = BTSIG_UUID_KIND_16;
            uuid.as.u16 = btsig_uuid16_read(octets);
        } else {
            uuid.kind = BTSIG_UUID_KIND_128;
            memcpy(uuid.as.u128, octets, BTSIG_UUID128_OCTETS);
        }
        memcpy(output + field->member.offset, &uuid, sizeof uuid);
    }
    *octet = input.size;
    return codec_accept(input);
}

btsig_error codec_decode_tail(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                              const FieldRefs* refs, size_t* octet) {
    if (field->wire.type == BTSIG_WIRE_UTF8) {
        return decode_utf8(input, output, field, octet);
    }
    if (field->wire.type == BTSIG_WIRE_GATT_UUID) {
        return decode_uuid(input, output, field, refs, octet);
    }
    return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, input);
}

static btsig_error encode_utf8(const uint8_t* base, const CodecSink* sink, const btsig_field_descriptor* field,
                               const FieldRefs* refs, size_t* octet) {
    const btsig_bytes buffer = codec_sink_bytes(sink);
    uint16_t length = 0;
    memcpy(&length, base + field->member.offset, sizeof length);
    if (length > field->wire.utf8_capacity) {
        return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, buffer);
    }
    if (*octet > sink->size || length > sink->size - *octet) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, refs->name, buffer);
    }
    if (sink->write && length != 0) {
        memcpy(sink->out + *octet, base + field->member.offset + sizeof(uint16_t), length);
    }
    *octet += length;
    return codec_accept(buffer);
}

static btsig_error encode_uuid(const uint8_t* base, const CodecSink* sink, const btsig_field_descriptor* field,
                               const FieldRefs* refs, size_t* octet) {
    const btsig_bytes buffer = codec_sink_bytes(sink);
    btsig_uuid uuid;
    memcpy(&uuid, base + field->member.offset, sizeof uuid);
    size_t length = 0;
    if (uuid.kind == BTSIG_UUID_KIND_16) {
        length = BTSIG_UUID16_OCTETS;
    } else if (uuid.kind == BTSIG_UUID_KIND_128) {
        length = BTSIG_UUID128_OCTETS;
    } else {
        return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, buffer);
    }
    if (*octet > sink->size || length > sink->size - *octet) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, refs->name, buffer);
    }
    if (sink->write) {
        uint8_t* out = sink->out + *octet;
        if (length == BTSIG_UUID16_OCTETS) {
            btsig_uuid16_write(uuid.as.u16, out);
        } else {
            memcpy(out, uuid.as.u128, BTSIG_UUID128_OCTETS);
        }
    }
    *octet += length;
    return codec_accept(buffer);
}

btsig_error codec_encode_tail(const uint8_t* base, const CodecSink* sink, const btsig_field_descriptor* field,
                              const FieldRefs* refs, size_t* octet) {
    if (field->wire.type == BTSIG_WIRE_UTF8) {
        return encode_utf8(base, sink, field, refs, octet);
    }
    if (field->wire.type == BTSIG_WIRE_GATT_UUID) {
        return encode_uuid(base, sink, field, refs, octet);
    }
    return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, codec_sink_bytes(sink));
}
