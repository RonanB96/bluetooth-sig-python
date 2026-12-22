#include "btsig/wire/word.h"

#include <string.h>

#include "internal.h"

// A stated element count has one width. A count taken from the remaining value does not.
static bool fixed_count(const btsig_field_descriptor* field) {
    return field->wire.count_prefixed == 0 && field->wire.array_minimum == field->wire.array_capacity;
}

static bool unrestricted_octets(const btsig_field_descriptor* field) {
    return field->wire.type == BTSIG_WIRE_UINT8 && field->limits.raw_minimum == 0 &&
           field->limits.raw_maximum == UINT8_MAX && field->limits.flag_mask == 0 && field->limits.allowed.count == 0 &&
           field->limits.sentinels.count == 0;
}

static uint64_t decode_array_count(const btsig_field_descriptor* field, int64_t prefix, size_t remaining,
                                   size_t width) {
    if (field->wire.count_prefixed != 0) {
        return (uint64_t)prefix;
    }
    if (fixed_count(field)) {
        return field->wire.array_capacity;
    }
    return remaining / width;
}

static bool decode_array_length_ok(const btsig_field_descriptor* field, uint64_t count, size_t remaining,
                                   size_t width) {
    if (!fixed_count(field) && field->wire.count_prefixed == 0 && remaining % width != 0) {
        return false;
    }
    return count >= field->wire.array_minimum && count <= field->wire.array_capacity;
}

static btsig_error decode_uint128_array(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                                        uint64_t count, size_t width, size_t* octet) {
    if (output) {
        memcpy(output + field->member.offset + codec_array_data_offset(field), input.data + *octet,
               (size_t)count * width);
    }
    *octet += (size_t)count * width;
    return codec_accept(input);
}

static btsig_error decode_scalar_array(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                                       const FieldRefs* refs, uint16_t length, size_t width, size_t* octet) {
    const size_t data_offset = codec_array_data_offset(field);
    const size_t stride = codec_array_element_size(field);
    for (size_t i = 0; i < length; ++i) {
        int64_t raw;
        btsig_error status = btsig_wire_read(input.data + *octet, width, field->wire.type, &raw);
        if (status.status != BTSIG_OK) {
            return codec_annotate(status, refs->name, input);
        }
        if (!codec_value_accepted(raw, field, refs->allowed)) {
            return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, input);
        }
        if (output && !codec_store_member(output + data_offset + i * stride, field, raw)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, input);
        }
        *octet += width;
    }
    return codec_accept(input);
}

btsig_error codec_decode_array(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                               const FieldRefs* refs, int64_t prefix, size_t* octet) {
    const size_t width = btsig_wire_width(field->wire.type);
    const size_t remaining = input.size - *octet;
    const uint64_t count = decode_array_count(field, prefix, remaining, width);
    if (!decode_array_length_ok(field, count, remaining, width)) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, refs->name, input);
    }
    const uint16_t length = (uint16_t)count;
    if (unrestricted_octets(field)) {
        return codec_decode_octets(input, output, field, refs->name, length, octet);
    }
    if (count > remaining / width) {
        return codec_make_error(BTSIG_INSUFFICIENT_DATA, refs->name, input);
    }
    if (output) {
        memcpy(output + field->member.offset, &length, sizeof length);
    }
    if (field->member.kind == BTSIG_VALUE_UINT128) {
        return decode_uint128_array(input, output, field, count, width, octet);
    }
    return decode_scalar_array(input, output, field, refs, length, width, octet);
}

static bool encode_array_count_ok(const btsig_field_descriptor* field, uint16_t count, int64_t prefix) {
    if (count < field->wire.array_minimum || count > field->wire.array_capacity) {
        return false;
    }
    return field->wire.count_prefixed == 0 || count == prefix;
}

static uint16_t trim_boolean8_array(const btsig_field_descriptor* field, const uint8_t* data, uint16_t count) {
    if (field->wire.type != BTSIG_WIRE_BOOLEAN8 || field->wire.count_prefixed != 0) {
        return count;
    }
    while (count > field->wire.array_minimum && data[count - 1] == 0) {
        --count;
    }
    return count;
}

static btsig_error encode_uint128_array(const CodecSink* sink, const uint8_t* data, uint16_t count, size_t width,
                                        size_t* octet) {
    if (sink->write) {
        memcpy(sink->out + *octet, data, (size_t)count * width);
    }
    *octet += (size_t)count * width;
    return codec_accept(codec_sink_bytes(sink));
}

static btsig_error encode_scalar_array(const CodecSink* sink, const btsig_field_descriptor* field,
                                       const FieldRefs* refs, const uint8_t* data, uint16_t count, size_t width,
                                       size_t* octet) {
    const btsig_bytes bytes = codec_sink_bytes(sink);
    const size_t stride = codec_array_element_size(field);
    for (size_t i = 0; i < count; ++i) {
        int64_t raw;
        btsig_error status = codec_load_integer(data + i * stride, field->member.kind, &raw);
        if (status.status != BTSIG_OK) {
            return codec_annotate(status, refs->name, bytes);
        }
        if (!codec_value_accepted(raw, field, refs->allowed)) {
            return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, bytes);
        }
        if (sink->write) {
            status = btsig_wire_write(sink->out + *octet, width, raw);
            if (status.status != BTSIG_OK) {
                return codec_annotate(status, refs->name, bytes);
            }
        }
        *octet += width;
    }
    return codec_accept(bytes);
}

btsig_error codec_encode_array(const uint8_t* base, const CodecSink* sink, const btsig_field_descriptor* field,
                               const FieldRefs* refs, int64_t prefix, size_t* octet) {
    const btsig_bytes bytes = codec_sink_bytes(sink);
    const size_t width = btsig_wire_width(field->wire.type);
    const uint8_t* member = base + field->member.offset;
    uint16_t count;
    memcpy(&count, member, sizeof count);
    if (!encode_array_count_ok(field, count, prefix)) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, refs->name, bytes);
    }
    if (unrestricted_octets(field)) {
        return codec_encode_octets(member, sink, refs->name, count, octet);
    }
    if (count > (sink->size - *octet) / width) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, refs->name, bytes);
    }
    const uint8_t* data = member + codec_array_data_offset(field);
    count = trim_boolean8_array(field, data, count);
    if (field->member.kind == BTSIG_VALUE_UINT128) {
        return encode_uint128_array(sink, data, count, width, octet);
    }
    return encode_scalar_array(sink, field, refs, data, count, width, octet);
}
