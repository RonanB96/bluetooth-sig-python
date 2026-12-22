#ifndef BTSIG_CODEC_INTERNAL_H
#define BTSIG_CODEC_INTERNAL_H

// Private to the codec units. Each unit owns one concern; see the file named beside each group.

#include "btsig/codec/codec.h"
#include "btsig/types/uint128.h"
#include "btsig/wire/bitfield.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { ATT_MAX_VALUE_OCTETS = 512, PRESENCE_CODE_MAX = 15 };

// Wire layout of one descriptor.
typedef struct MeasuredWire {
    size_t fixed_octets;
    bool utf8_tail;
    // The last field is a UUID of 2 or 16 octets.
    bool uuid_tail;
    bool arrays;
    bool bit_packed;
    // Some rows are gated by the leading flags word, so the wire length depends on the value.
    // fixed_octets then counts only the rows that are always present.
    bool optional;
    uint16_t utf8_capacity;
    const btsig_context* context;
} MeasuredWire;

// Descriptor tables that one field points into.
typedef struct FieldRefs {
    const char* name;
    const btsig_sentinel* sentinels;
    const int64_t* allowed;
} FieldRefs;

// Destination of an encode. With `write` false the same checks run and no byte is written.
typedef struct CodecSink {
    uint8_t* out;
    size_t size;
    bool write;
} CodecSink;

// error.c
btsig_error codec_make_error(btsig_status status, const char* field, btsig_bytes bytes);
btsig_error codec_annotate(btsig_error error, const char* field, btsig_bytes bytes);
// A successful result that carries `bytes`.
btsig_error codec_accept(btsig_bytes bytes);

// The destination as a span, for results that report it.
static inline btsig_bytes codec_sink_bytes(const CodecSink* sink) {
    return (btsig_bytes){sink->out, sink->size};
}

// bits.c: bit slices that share a flags word.
uint64_t codec_reserved_mask(const btsig_characteristic_descriptor* descriptor, size_t index);
btsig_status codec_separate_reserved(int64_t raw, const btsig_field_descriptor* field, uint64_t reserved,
                                     int64_t* stored);
bool codec_slice_valid(const btsig_characteristic_descriptor* descriptor, size_t index, uint64_t* occupied);

// layout.c
btsig_error codec_measure_wire(const btsig_characteristic_descriptor* descriptor, const btsig_context* context,
                               MeasuredWire* measured);
// Replace an attached-characteristic row with the attached scalar format. False when context is missing or the
// attached descriptor is not one scalar field.
bool codec_resolve_attached(const btsig_field_descriptor* field, const btsig_context* context,
                            btsig_field_descriptor* resolved);
// True when a row is on the wire, given the raw word of the leading field.
bool codec_row_present(const btsig_field_descriptor* field, int64_t leading_raw);

// field.c: stored rows to working views.
// Fills `view` from row `index`. False means the row has an unknown concern bit, concern data outside the table, or a
// wire type with no domain.
bool codec_field_load(const btsig_characteristic_descriptor* descriptor, size_t index, btsig_field_descriptor* view);
// Octets of concern data that the concern at bit position `bit` of btsig_concern occupies. Zero for an unknown bit.
size_t codec_concern_octets(size_t bit);
// The raw domain a row without a stored range accepts. `slice_width` is zero unless the row is a bit slice.
bool codec_wire_domain(uint8_t type, uint8_t slice_width, int64_t* minimum, int64_t* maximum);

// scale.c: raw wire values to and from members.
double codec_scale_raw(int64_t raw, const btsig_field_descriptor* field);
btsig_error codec_raw_from_scaled(double member, const btsig_field_descriptor* field, int64_t* raw);

// check.c: sentinels, ranges and allowed codes.
FieldRefs codec_field_refs(const btsig_characteristic_descriptor* descriptor, const btsig_field_descriptor* field);
const btsig_sentinel* codec_find_sentinel(const btsig_sentinel* sentinels, uint16_t count, int64_t raw);
const btsig_sentinel* codec_find_sentinel_by_meaning(const btsig_sentinel* sentinels, uint16_t count,
                                                     btsig_sentinel_meaning meaning);
btsig_status codec_sentinel_status(btsig_sentinel_meaning meaning);
bool codec_status_to_sentinel_meaning(btsig_status status, btsig_sentinel_meaning* meaning);
bool codec_is_sentinel_status(btsig_status status);
bool codec_value_accepted(int64_t raw, const btsig_field_descriptor* field, const int64_t* allowed);
// True when a row with this presence gate is on the wire, given the raw word of the leading field.
bool codec_present(uint8_t presence, int64_t leading_raw);

// member.c: the C struct member a field is stored in.
bool codec_member_fits(const btsig_field_descriptor* field, size_t struct_size);
bool codec_member_storable(const btsig_field_descriptor* field);
size_t codec_array_data_offset(const btsig_field_descriptor* field);
size_t codec_array_element_size(const btsig_field_descriptor* field);
bool codec_store_member(uint8_t* base, const btsig_field_descriptor* field, int64_t raw);
btsig_error codec_store_uint128(uint8_t* base, const btsig_field_descriptor* field, const btsig_uint128 value);
btsig_error codec_load_uint128(const uint8_t* base, const btsig_field_descriptor* field, btsig_uint128 value);
btsig_error codec_load_integer(const uint8_t* address, btsig_value_kind kind, int64_t* raw);
btsig_error codec_load_scalar(const uint8_t* base, const btsig_field_descriptor* field, int64_t* raw);

// Counted byte members store a uint16_t length immediately before their octets.
btsig_error codec_decode_octets(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                                const char* name, uint16_t length, size_t* octet);
btsig_error codec_encode_octets(const uint8_t* member, const CodecSink* sink, const char* name, uint16_t length,
                                size_t* octet);

// tail.c: counted UTF-8 and UUID members occupying the remaining octets.
// Called after layout and member validation; a null output or non-writing sink validates without copying.
btsig_error codec_decode_tail(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                              const FieldRefs* refs, size_t* octet);
btsig_error codec_encode_tail(const uint8_t* base, const CodecSink* sink, const btsig_field_descriptor* field,
                              const FieldRefs* refs, size_t* octet);

// decode.c and encode.c: scalar conversion and one pass over every field.
btsig_error codec_decode_array(btsig_bytes input, uint8_t* output, const btsig_field_descriptor* field,
                               const FieldRefs* refs, int64_t prefix, size_t* octet);
btsig_error codec_encode_array(const uint8_t* base, const CodecSink* sink, const btsig_field_descriptor* field,
                               const FieldRefs* refs, int64_t prefix, size_t* octet);
// A null `output` validates the input and writes nothing.
btsig_error codec_decode_fields(const btsig_characteristic_descriptor* descriptor, btsig_bytes input,
                                const MeasuredWire* measured, uint8_t* output);
btsig_error codec_encode_fields(const btsig_characteristic_descriptor* descriptor, btsig_status status,
                                const uint8_t* base, const CodecSink* sink, const MeasuredWire* measured,
                                size_t* produced);
bool codec_sentinel_encode_needs_value(const btsig_characteristic_descriptor* descriptor);
// True when exactly one field declares `meaning`, so encode_sentinel may stamp that
// field even if the caller's value is not already the sentinel raw.
bool codec_sentinel_meaning_unique(const btsig_characteristic_descriptor* descriptor, btsig_sentinel_meaning meaning);

#endif
