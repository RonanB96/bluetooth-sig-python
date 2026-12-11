/**
 * @file
 * @brief Iterate Advertising Data structures and decode supported payloads.
 */
#ifndef BTSIG_ADVERTISING_ADVERTISING_H
#define BTSIG_ADVERTISING_ADVERTISING_H

#include "btsig/types/status.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** One length-type-value Advertising Data structure. */
typedef struct btsig_ad_structure {
    uint8_t type;
    btsig_bytes data;
} btsig_ad_structure;

/** Cursor over the significant part of one advertising payload. */
typedef struct btsig_ad_iterator {
    btsig_bytes remaining;
} btsig_ad_iterator;

/** Initialise an iterator over one advertising payload. */
btsig_error btsig_ad_iter_init(btsig_bytes payload, btsig_ad_iterator* iterator);

/**
 * Read the next Advertising Data structure.
 *
 * A zero-length terminator or exhausted input returns @ref BTSIG_OK with
 * `found` false. A length that exceeds the remaining payload returns
 * @ref BTSIG_INSUFFICIENT_DATA.
 */
btsig_error btsig_ad_iter_next(btsig_ad_iterator* iterator, btsig_ad_structure* structure, bool* found);

/**
 * Decode one supported AD payload into its generated public value.
 *
 * `value_size` must be at least the generated value size. Unknown or
 * unsupported types return @ref BTSIG_UNKNOWN_AD_TYPE.
 */
btsig_error btsig_ad_decode_payload(uint8_t type, btsig_bytes payload, const btsig_context* context, void* value,
                                    size_t value_size);

#ifdef __cplusplus
}
#endif

#endif // BTSIG_ADVERTISING_ADVERTISING_H
