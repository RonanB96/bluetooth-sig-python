#include "btsig/types/uuid.h"

#include <string.h>

#include "internal.h"

btsig_error codec_decode_octets(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                                const char* name, uint16_t length, size_t* octet) {
    if (*octet > input.size || length > input.size - *octet) {
        return codec_make_error(BTSIG_INSUFFICIENT_DATA, name, input);
    }
    if (output != NULL) {
        if (length != 0) {
            memcpy(output + field->member.offset + sizeof length, input.data + *octet, length);
        }
        memcpy(output + field->member.offset, &length, sizeof length);
    }
    *octet += length;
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
        // The layout check bounds the entire UTF-8 tail by its uint16_t capacity.
        return codec_decode_octets(input, output, field, refs->name, (uint16_t)(input.size - *octet), octet);
    }
    if (field->wire.type == BTSIG_WIRE_GATT_UUID) {
        return decode_uuid(input, output, field, refs, octet);
    }
    return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, input);
}

btsig_error codec_encode_octets(const uint8_t* member, const CodecSink* sink, const char* name, uint16_t length,
                                size_t* octet) {
    const btsig_bytes buffer = codec_sink_bytes(sink);
    if (*octet > sink->size || length > sink->size - *octet) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, name, buffer);
    }
    if (sink->write && length != 0) {
        memcpy(sink->out + *octet, member + sizeof length, length);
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
        const uint8_t* member = base + field->member.offset;
        uint16_t length;
        memcpy(&length, member, sizeof length);
        if (length > field->wire.utf8_capacity) {
            return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, codec_sink_bytes(sink));
        }
        return codec_encode_octets(member, sink, refs->name, length, octet);
    }
    if (field->wire.type == BTSIG_WIRE_GATT_UUID) {
        return encode_uuid(base, sink, field, refs, octet);
    }
    return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, codec_sink_bytes(sink));
}
