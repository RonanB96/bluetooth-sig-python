#include "codec_fakes.h"

#include <string.h>

#include "internal.h"

static btsig_status measure_status = BTSIG_OK;
static btsig_status decode_status = BTSIG_OK;
static btsig_status encode_status = BTSIG_OK;
static bool field_loads = true;
static uint8_t queued_byte;
static size_t measure_calls;
static size_t decode_calls;
static size_t encode_calls;
static size_t field_load_calls;
static size_t nonwriting_encodes;

void codec_fakes_reset(void) {
    measure_status = BTSIG_OK;
    decode_status = BTSIG_OK;
    encode_status = BTSIG_OK;
    field_loads = true;
    queued_byte = 0;
    measure_calls = 0;
    decode_calls = 0;
    encode_calls = 0;
    field_load_calls = 0;
    nonwriting_encodes = 0;
}

void codec_fakes_set_measure_status(btsig_status status) {
    measure_status = status;
}

void codec_fakes_set_decode_status(btsig_status status) {
    decode_status = status;
}

void codec_fakes_set_encode_status(btsig_status status) {
    encode_status = status;
}

void codec_fakes_set_field_load(bool loaded) {
    field_loads = loaded;
}

void codec_fakes_set_queued_byte(uint8_t value) {
    queued_byte = value;
}

size_t codec_fakes_measure_calls(void) {
    return measure_calls;
}

size_t codec_fakes_decode_calls(void) {
    return decode_calls;
}

size_t codec_fakes_encode_calls(void) {
    return encode_calls;
}

size_t codec_fakes_field_load_calls(void) {
    return field_load_calls;
}

size_t codec_fakes_nonwriting_encodes(void) {
    return nonwriting_encodes;
}

btsig_error codec_measure_wire(const btsig_characteristic_descriptor* descriptor, const btsig_context* context,
                               MeasuredWire* measured) {
    (void)descriptor;
    (void)context;
    ++measure_calls;
    *measured = (MeasuredWire){.fixed_octets = 1};
    return codec_make_error(measure_status, NULL, (btsig_bytes){0});
}

bool codec_field_load(const btsig_characteristic_descriptor* descriptor, size_t index, btsig_field_descriptor* field) {
    (void)descriptor;
    (void)index;
    ++field_load_calls;
    *field = (btsig_field_descriptor){0};
    field->wire.bit_width = 1;
    return field_loads;
}

btsig_error codec_decode_fields(const btsig_characteristic_descriptor* descriptor, btsig_bytes input,
                                const MeasuredWire* measured, uint8_t* output) {
    (void)descriptor;
    (void)measured;
    ++decode_calls;
    if (decode_status != BTSIG_OK) {
        return codec_make_error(decode_status, "fake", input);
    }
    if (output != NULL) {
        *output = input.data != NULL ? input.data[0] : queued_byte;
    }
    return codec_accept(input);
}

btsig_error codec_encode_fields(const btsig_characteristic_descriptor* descriptor, btsig_status status,
                                const uint8_t* base, const CodecSink* sink, const MeasuredWire* measured,
                                size_t* produced) {
    (void)descriptor;
    (void)status;
    (void)measured;
    ++encode_calls;
    if (!sink->write) {
        ++nonwriting_encodes;
    }
    if (sink->size == 0) {
        return codec_make_error(BTSIG_BUFFER_TOO_SMALL, "fake", codec_sink_bytes(sink));
    }
    if (encode_status != BTSIG_OK) {
        return codec_make_error(encode_status, "fake", codec_sink_bytes(sink));
    }
    *produced = 1;
    if (sink->write && sink->out != NULL) {
        sink->out[0] = base[0];
    }
    return codec_accept((btsig_bytes){sink->out, 1});
}
