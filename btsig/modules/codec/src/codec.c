#include "btsig/types/uuid.h"

#include <string.h>

#include "internal.h"

static bool decode_status_is_sentinel(btsig_status status) {
    return status == BTSIG_NOT_KNOWN || status == BTSIG_NOT_VALID || status == BTSIG_NOT_CONFIGURED ||
           status == BTSIG_OR_GREATER || status == BTSIG_NOT_AVAILABLE;
}

static bool decode_call_valid(const btsig_characteristic_descriptor* descriptor, btsig_bytes input, const void* value) {
    return descriptor != NULL && value != NULL && (input.data != NULL || input.size == 0);
}

static bool decode_fixed_length_ok(const MeasuredWire* measured, size_t size) {
    return measured->utf8_tail || measured->uuid_tail || measured->optional || measured->arrays ||
           size == measured->fixed_octets;
}

static bool decode_uuid_tail_ok(const MeasuredWire* measured, size_t size) {
    if (!measured->uuid_tail) {
        return true;
    }
    const size_t tail = size - measured->fixed_octets;
    return tail == BTSIG_UUID16_OCTETS || tail == BTSIG_UUID128_OCTETS;
}

static btsig_error decode_length_valid(const MeasuredWire* measured, btsig_bytes input) {
    if (input.size < measured->fixed_octets) {
        return codec_make_error(BTSIG_INSUFFICIENT_DATA, NULL, input);
    }
    if (measured->arrays && input.size > ATT_MAX_VALUE_OCTETS) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, NULL, input);
    }
    if (!decode_fixed_length_ok(measured, input.size)) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, NULL, input);
    }
    if (measured->utf8_tail && input.size - measured->fixed_octets > measured->utf8_capacity) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, NULL, input);
    }
    if (!decode_uuid_tail_ok(measured, input.size)) {
        return codec_make_error(BTSIG_LENGTH_MISMATCH, NULL, input);
    }
    return codec_make_error(BTSIG_OK, NULL, input);
}

static bool decode_should_store(btsig_status status, uint16_t field_count) {
    return status == BTSIG_OK || (decode_status_is_sentinel(status) && field_count > 1U);
}

btsig_error btsig_codec_decode(const btsig_characteristic_descriptor* descriptor, btsig_bytes input,
                               const btsig_context* context, void* value, size_t value_size) {
    if (!decode_call_valid(descriptor, input, value)) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, input);
    }
    if (value_size < descriptor->layout.size) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, NULL, input);
    }
    MeasuredWire measured = {0};
    const btsig_error measured_error = codec_measure_wire(descriptor, context, &measured);
    if (measured_error.status != BTSIG_OK) {
        return codec_annotate(measured_error, NULL, input);
    }
    const btsig_error length_error = decode_length_valid(&measured, input);
    if (length_error.status != BTSIG_OK) {
        return length_error;
    }
    // The first pass writes nothing, so a rejected input leaves the caller's value unchanged.
    // A single-field sentinel also leaves the value unchanged. A compound sentinel still stores
    // the field schema values, including declared specials, so encode can reverse the same payload.
    const btsig_error accepted = codec_decode_fields(descriptor, input, &measured, NULL);
    if (!decode_should_store(accepted.status, descriptor->layout.field_count)) {
        return accepted;
    }
    uint8_t* output = value;
    memset(output, 0, descriptor->layout.size);
    return codec_decode_fields(descriptor, input, &measured, output);
}

static bool encode_status_supported(btsig_status status) {
    return status == BTSIG_OK || status == BTSIG_NOT_KNOWN || status == BTSIG_NOT_VALID ||
           status == BTSIG_NOT_CONFIGURED || status == BTSIG_OR_GREATER || status == BTSIG_NOT_AVAILABLE;
}

typedef struct {
    const btsig_characteristic_descriptor* descriptor;
    const btsig_context* context;
    btsig_status status;
    const void* value;
    size_t value_size;
    uint8_t* out;
    size_t out_size;
    size_t* written;
    bool write;
} EncodeValueCall;

static btsig_error encode_value_bit_packed(uint8_t* out, size_t out_size, const MeasuredWire* measured, bool write,
                                           btsig_bytes buffer) {
    if (out_size < measured->fixed_octets) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, NULL, buffer);
    }
    // write_bits only sets bits that are present, so the caller's bytes start clear.
    if (write && measured->fixed_octets != 0) {
        if (out == NULL) {
            return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
        }
        memset(out, 0, measured->fixed_octets);
    }
    return codec_accept(buffer);
}

static btsig_error encode_value_call_valid(const EncodeValueCall* call, btsig_bytes buffer) {
    // A rejected call has not written `out`, so the span stays empty.
    if (call->descriptor == NULL || call->written == NULL || (call->out == NULL && call->out_size != 0) ||
        !encode_status_supported(call->status)) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    if (call->status == BTSIG_OK && call->value == NULL) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    if (call->value != NULL && call->value_size < call->descriptor->layout.size) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, NULL, buffer);
    }
    return codec_accept(buffer);
}

static btsig_error encode_value(const EncodeValueCall* call) {
    const btsig_bytes buffer = {call->out, call->out_size};
    const btsig_error valid = encode_value_call_valid(call, buffer);
    if (valid.status != BTSIG_OK) {
        return valid;
    }
    size_t* const written = call->written;
    if (written == NULL) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    if (call->write && call->out_size != 0 && call->out == NULL) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, buffer);
    }
    MeasuredWire measured = {0};
    const btsig_error measured_error = codec_measure_wire(call->descriptor, call->context, &measured);
    if (measured_error.status != BTSIG_OK) {
        return codec_annotate(measured_error, NULL, buffer);
    }
    if (measured.bit_packed) {
        const btsig_error prepared = encode_value_bit_packed(call->out, call->out_size, &measured, call->write, buffer);
        if (prepared.status != BTSIG_OK) {
            return prepared;
        }
    }
    const CodecSink sink = {call->out, call->out_size, call->write};
    size_t produced = 0;
    const btsig_error encoded =
        codec_encode_fields(call->descriptor, call->status, call->value, &sink, &measured, &produced);
    if (encoded.status == BTSIG_OK) {
        if (measured.arrays && produced > ATT_MAX_VALUE_OCTETS) {
            return codec_make_error(BTSIG_LENGTH_MISMATCH, NULL, buffer);
        }
        *written = produced;
    }
    return encoded;
}

static btsig_error encode_checked(const btsig_characteristic_descriptor* descriptor, const btsig_context* context,
                                  btsig_status status, const void* value, size_t value_size, uint8_t* out,
                                  size_t out_size, size_t* written) {
    if (written != NULL && descriptor != NULL && descriptor->tables.fields != NULL) {
        for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
            btsig_field_descriptor field;
            if (codec_field_load(descriptor, index, &field) && field.wire.bit_width == 0 &&
                !field.wire.array_capacity) {
                continue;
            }
            size_t checked_size = 0;
            const EncodeValueCall checked_call = {descriptor, context,  status,        value, value_size,
                                                  out,        out_size, &checked_size, false};
            const btsig_error checked = encode_value(&checked_call);
            if (checked.status != BTSIG_OK) {
                return checked;
            }
            break;
        }
    }
    if (written == NULL) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    const EncodeValueCall call = {descriptor, context, status, value, value_size, out, out_size, written, true};
    return encode_value(&call);
}

btsig_error btsig_codec_encode(const btsig_characteristic_descriptor* descriptor, const void* value, size_t value_size,
                               uint8_t* out, size_t out_size, size_t* written) {
    return encode_checked(descriptor, NULL, BTSIG_OK, value, value_size, out, out_size, written);
}

btsig_error btsig_codec_encode_with_context(const btsig_characteristic_descriptor* descriptor,
                                            const btsig_context* context, const void* value, size_t value_size,
                                            uint8_t* out, size_t out_size, size_t* written) {
    return encode_checked(descriptor, context, BTSIG_OK, value, value_size, out, out_size, written);
}

btsig_error btsig_codec_encode_sentinel_with_context(const btsig_characteristic_descriptor* descriptor,
                                                     const btsig_context* context, btsig_status status,
                                                     const void* value, size_t value_size, uint8_t* out,
                                                     size_t out_size, size_t* written) {
    if (status == BTSIG_OK) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    if (value == NULL && codec_sentinel_encode_needs_value(descriptor)) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    return encode_checked(descriptor, context, status, value, value_size, out, out_size, written);
}

btsig_error btsig_codec_encode_sentinel(const btsig_characteristic_descriptor* descriptor, btsig_status status,
                                        const void* value, size_t value_size, uint8_t* out, size_t out_size,
                                        size_t* written) {
    return btsig_codec_encode_sentinel_with_context(descriptor, NULL, status, value, value_size, out, out_size,
                                                    written);
}
