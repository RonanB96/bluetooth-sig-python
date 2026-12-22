#ifndef BTSIG_CODEC_CODEC_H
#define BTSIG_CODEC_CODEC_H

#include "btsig/schema/descriptor.h"
#include "btsig/types/status.h"

#ifdef __cplusplus
extern "C" {
#endif

// Every characteristic passes through these. They check the call, then apply the descriptor.
btsig_error btsig_codec_decode(const btsig_characteristic_descriptor* descriptor, btsig_bytes input,
                               const btsig_context* context, void* value, size_t value_size);

// status is BTSIG_OK to encode the typed value, or a sentinel status declared by the schema.
// value may be NULL only when status is a declared sentinel and every field declares that meaning.
// Mixed compound members keep known values and put the schema special in each unknown field.
btsig_error btsig_codec_encode(const btsig_characteristic_descriptor* descriptor, btsig_status status,
                               const void* value, size_t value_size, uint8_t* out, size_t out_size, size_t* written);

#ifdef __cplusplus
}
#endif

#endif
