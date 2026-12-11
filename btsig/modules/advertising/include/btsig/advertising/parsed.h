/**
 * @file
 * @brief Parse one complete, reassembled Advertising Data payload.
 */
#ifndef BTSIG_ADVERTISING_PARSED_H
#define BTSIG_ADVERTISING_PARSED_H

#include "btsig/advertising/advertising.h"
#include "btsig/schema/descriptor.h"
#include "btsig/types/status.h"

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** One raw LTV value and its optional typed interpretation. */
typedef struct btsig_ad_decoded_entry {
    /** Assigned AD type. */
    uint8_t type;
    /** Borrowed raw value octets from the input payload. */
    btsig_bytes raw;
    /** Descriptor used for decoding, or NULL when unsupported. */
    const btsig_schema_descriptor* descriptor;
    /** Aligned typed value in caller scratch, or NULL when unsupported. */
    void* value;
    /** Size of the typed value, or zero when unsupported. */
    size_t value_size;
    /** Per-entry decode or unknown-type result. */
    btsig_error error;
} btsig_ad_decoded_entry;

/**
 * Parse one reassembled payload into bounded caller-owned entries.
 *
 * Unsupported types and typed-value failures are recorded in an entry and
 * parsing continues. Fatal framing or storage failure leaves all output spans,
 * scratch, and `entry_count` unchanged. The payload must remain stable while
 * borrowed raw spans are used. The payload, entry span, scratch, and
 * `entry_count` storage must not overlap.
 */
btsig_error btsig_ad_parse_payload(btsig_bytes payload, const btsig_context* context, btsig_ad_decoded_entry* entries,
                                   size_t entry_capacity, void* scratch, size_t scratch_size, size_t* entry_count);

#ifdef __cplusplus
}
#endif

#endif // BTSIG_ADVERTISING_PARSED_H
