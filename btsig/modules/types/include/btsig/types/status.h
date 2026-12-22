/**
 * @file
 * @brief Common characteristic data and operation results.
 *
 * @par Generated API conventions
 * Decode requires value. Encode requires written. Encode value may be NULL only for a declared
 * sentinel status when every field declares that meaning.
 * Data pointers may be NULL only with zero size or capacity; context may be NULL.
 * Source data must remain stable during a call. Source, destination and byte-count storage must not overlap.
 * Failed decode preserves the value; failed encode preserves the byte count.
 */
#ifndef BTSIG_TYPES_STATUS_H
#define BTSIG_TYPES_STATUS_H

#include <stddef.h>
#include <stdint.h>

/** @brief Characteristic operation status. */
typedef enum btsig_status {
    /** Operation succeeded. */
    BTSIG_OK = 0,
    /** Not enough characteristic data. */
    BTSIG_INSUFFICIENT_DATA = 1,
    /** Characteristic data length does not match the schema. */
    BTSIG_LENGTH_MISMATCH = 2,
    /** Unrecognised characteristic UUID. */
    BTSIG_UNKNOWN_UUID = 3,
    /** Value is not permitted or cannot be represented. */
    BTSIG_OUT_OF_RANGE = 4,
    /** Destination capacity is insufficient. */
    BTSIG_BUFFER_TOO_SMALL = 5,
    /** Invalid argument. */
    BTSIG_INVALID_ARGUMENT = 6,
    /** Characteristic data contains a not-known value. */
    BTSIG_NOT_KNOWN = 7,
    /** Characteristic data contains a not-valid value. */
    BTSIG_NOT_VALID = 8,
    /** Characteristic data contains a not-configured value. */
    BTSIG_NOT_CONFIGURED = 9,
    /** Unrecognised or unsupported advertising data type. */
    BTSIG_UNKNOWN_AD_TYPE = 10,
    /** Characteristic data contains a declared or-greater sentinel. */
    BTSIG_OR_GREATER = 11,
    /** Descriptor data contains a declared not-available sentinel. */
    BTSIG_NOT_AVAILABLE = 12
} btsig_status;

typedef enum btsig_value_kind {
    BTSIG_VALUE_UINT8 = 0,
    BTSIG_VALUE_UINT16 = 1,
    BTSIG_VALUE_UINT32 = 2,
    BTSIG_VALUE_UINT64 = 3,
    BTSIG_VALUE_SINT8 = 4,
    BTSIG_VALUE_SINT16 = 5,
    BTSIG_VALUE_SINT32 = 6,
    BTSIG_VALUE_DOUBLE = 7,
    BTSIG_VALUE_UTF8 = 8,
    BTSIG_VALUE_UUID = 9,
    BTSIG_VALUE_UINT128 = 10,
    BTSIG_VALUE_SCALAR = 11
} btsig_value_kind;

/** @brief Characteristic data and its length. */
typedef struct btsig_bytes {
    /** Data pointer. */
    const uint8_t* data;
    /** Data length in bytes. */
    size_t size;
} btsig_bytes;

typedef struct btsig_characteristic btsig_characteristic;
typedef struct btsig_context btsig_context;

/**
 * @brief Characteristic operation result.
 *
 * Referenced data is borrowed; this result does not own its storage.
 */
typedef struct btsig_error {
    /** Operation status; @ref BTSIG_OK on success. */
    btsig_status status;
    /** Associated characteristic, or NULL when unavailable. */
    const btsig_characteristic* characteristic;
    /** Failing field name, or NULL when unavailable. */
    const char* field;
    /** Input data or output buffer associated with the result, when available. */
    btsig_bytes bytes;
} btsig_error;

/** @brief Result that carries only a status; every other member is empty. */
static inline btsig_error btsig_error_from_status(btsig_status status) {
    btsig_error error = {0};
    error.status = status;
    return error;
}

#endif
