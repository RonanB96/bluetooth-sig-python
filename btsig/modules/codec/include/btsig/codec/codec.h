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

// Encode the typed measurement. Does not take a sentinel status.
btsig_error btsig_codec_encode(const btsig_characteristic_descriptor* descriptor, const void* value, size_t value_size,
                               uint8_t* out, size_t out_size, size_t* written);

// Encode a schema whose wire format follows the attached characteristic in @p context.
btsig_error btsig_codec_encode_with_context(const btsig_characteristic_descriptor* descriptor,
                                            const btsig_context* context, const void* value, size_t value_size,
                                            uint8_t* out, size_t out_size, size_t* written);

// Encode a sentinel status declared by the schema. value may be NULL when every encoded field
// declares that status; otherwise value supplies the fields that stay measurements.
btsig_error btsig_codec_encode_sentinel(const btsig_characteristic_descriptor* descriptor, btsig_status status,
                                        const void* value, size_t value_size, uint8_t* out, size_t out_size,
                                        size_t* written);

// Encode a declared sentinel when the schema may follow an attached characteristic in @p context.
btsig_error btsig_codec_encode_sentinel_with_context(const btsig_characteristic_descriptor* descriptor,
                                                     const btsig_context* context, btsig_status status,
                                                     const void* value, size_t value_size, uint8_t* out,
                                                     size_t out_size, size_t* written);

#ifdef __cplusplus
}
#endif

#endif
