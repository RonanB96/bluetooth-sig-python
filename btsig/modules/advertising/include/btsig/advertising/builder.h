/**
 * @file
 * @brief Build Advertising Data payloads in caller-owned storage.
 */
#ifndef BTSIG_ADVERTISING_BUILDER_H
#define BTSIG_ADVERTISING_BUILDER_H

#include "btsig/advertising/advertising.h"
#include "btsig/types/status.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Allocation-free Advertising Data payload builder. */
typedef struct btsig_ad_builder {
    uint8_t* output;
    size_t capacity;
    size_t offset;
} btsig_ad_builder;

/** Initialise a builder over caller-owned output storage. */
btsig_error btsig_ad_builder_init(uint8_t* output, size_t capacity, btsig_ad_builder* builder);

/**
 * Encode and append one generated Advertising Data value.
 *
 * The value and builder output must not overlap.
 */
btsig_error btsig_ad_builder_append_typed(btsig_ad_builder* builder, uint8_t type, const void* value,
                                          size_t value_size);

/**
 * Append one raw value without interpreting it.
 *
 * The raw value and builder output must not overlap.
 */
btsig_error btsig_ad_builder_append_raw(btsig_ad_builder* builder, btsig_ad_structure structure);

/** Finish the payload, optionally appending one zero padding terminator. */
btsig_error btsig_ad_builder_finish(const btsig_ad_builder* builder, bool terminate, size_t* written);

#ifdef __cplusplus
}
#endif

#endif // BTSIG_ADVERTISING_BUILDER_H
