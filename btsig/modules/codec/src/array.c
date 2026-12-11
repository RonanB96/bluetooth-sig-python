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

btsig_error codec_decode_array(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                               const FieldRefs* refs, int64_t prefix, size_t* octet) {
    const size_t width = btsig_wire_width(field->wire.type);
    const size_t remaining = input.size - *octet;
    const bool fixed = fixed_count(field);
    const uint64_t count =
        field->wire.count_prefixed != 0 ? (uint64_t)prefix : (fixed ? field->wire.array_capacity : remaining / width);
    if ((!fixed && field->wire.count_prefixed == 0 && remaining % width != 0) || count < field->wire.array_minimum ||
        count > field->wire.array_capacity) {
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
    const size_t data_offset = codec_array_data_offset(field);
    if (field->member.kind == BTSIG_VALUE_UINT128) {
        if (count > remaining / width) {
            return codec_make_error(BTSIG_INSUFFICIENT_DATA, refs->name, input);
        }
        if (output) {
            memcpy(output + field->member.offset + data_offset, input.data + *octet, (size_t)count * width);
        }
        *octet += (size_t)count * width;
        return codec_accept(input);
    }
    for (size_t i = 0; i < length; ++i) {
        int64_t raw;
        btsig_error status = btsig_wire_read(input.data + *octet, width, field->wire.type, &raw);
        if (status.status != BTSIG_OK) {
            return codec_annotate(status, refs->name, input);
        }
        if (!codec_value_accepted(raw, field, refs->allowed)) {
            return codec_make_error(BTSIG_OUT_OF_RANGE, refs->name, input);
        }
        if (output && !codec_store_member(output + data_offset + i * width, field, raw)) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, refs->name, input);
        }
        *octet += width;
    }
    return codec_accept(input);
}

btsig_error codec_encode_array(const uint8_t* base, const CodecSink* sink, const btsig_field_descriptor* field,
                               const FieldRefs* refs, int64_t prefix, size_t* octet) {
    const btsig_bytes bytes = codec_sink_bytes(sink);
    const size_t width = btsig_wire_width(field->wire.type);
    const uint8_t* member = base + field->member.offset;
    uint16_t count;
    memcpy(&count, member, sizeof count);
    if (count < field->wire.array_minimum || count > field->wire.array_capacity ||
        (field->wire.count_prefixed && count != prefix)) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, refs->name, bytes);
    }
    if (unrestricted_octets(field)) {
        return codec_encode_octets(member, sink, refs->name, count, octet);
    }
    if (count > (sink->size - *octet) / width) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, refs->name, bytes);
    }
    const uint8_t* data = member + codec_array_data_offset(field);
    if (field->wire.type == BTSIG_WIRE_BOOLEAN8 && field->wire.count_prefixed == 0) {
        while (count > field->wire.array_minimum && data[count - 1] == 0) {
            --count;
        }
    }
    if (field->member.kind == BTSIG_VALUE_UINT128) {
        if (sink->write) {
            memcpy(sink->out + *octet, data, (size_t)count * width);
        }
        *octet += (size_t)count * width;
        return codec_accept(bytes);
    }
    for (size_t i = 0; i < count; ++i) {
        int64_t raw;
        btsig_error status = codec_load_integer(data + i * width, field->member.kind, &raw);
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
