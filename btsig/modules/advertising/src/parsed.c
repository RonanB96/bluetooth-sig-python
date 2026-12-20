#include "btsig/advertising/parsed.h"

#include "btsig/ad/ad_types.h"
#include "btsig/codec/codec.h"

#include <stdint.h>
#include <string.h>

typedef struct scratch_cursor {
    const uint8_t* base;
    size_t used;
    size_t size;
} scratch_cursor;

static bool invalid_span(const void* data, size_t size) {
    return data == NULL && size != 0;
}

static bool align_cursor(scratch_cursor* cursor) {
    const uintptr_t address = (uintptr_t)cursor->base + (uintptr_t)cursor->used;
    const uintptr_t alignment = (uintptr_t) _Alignof(max_align_t);
    const uintptr_t remainder = address % alignment;
    const size_t padding = remainder == 0 ? 0 : (size_t)(alignment - remainder);
    if (padding > cursor->size - cursor->used) {
        return false;
    }
    cursor->used += padding;
    return true;
}

static btsig_error reserve_typed_value(scratch_cursor* cursor, size_t value_size, void** value) {
    if (value_size == 0) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    if (!align_cursor(cursor) || value_size > cursor->size - cursor->used) {
        return btsig_error_from_status(BTSIG_BUFFER_TOO_SMALL);
    }
    *value = (void*)(cursor->base + cursor->used);
    cursor->used += value_size;
    return btsig_error_from_status(BTSIG_OK);
}

static btsig_error preflight(btsig_bytes payload, size_t entry_capacity, void* scratch, size_t scratch_size,
                             size_t* count, size_t* scratch_used) {
    btsig_ad_iterator iterator = {0};
    btsig_error error = btsig_ad_iter_init(payload, &iterator);
    if (error.status != BTSIG_OK) {
        return error;
    }
    scratch_cursor cursor = {(const uint8_t*)scratch, 0, scratch_size};
    *count = 0;
    for (;;) {
        btsig_ad_structure structure = {0};
        bool found = false;
        error = btsig_ad_iter_next(&iterator, &structure, &found);
        if (error.status != BTSIG_OK) {
            return error;
        }
        if (!found) {
            *scratch_used = cursor.used;
            return btsig_error_from_status(BTSIG_OK);
        }
        if (*count == entry_capacity) {
            return btsig_error_from_status(BTSIG_BUFFER_TOO_SMALL);
        }
        const btsig_schema_descriptor* descriptor = btsig_ad_type_descriptor(structure.type);
        if (descriptor != NULL) {
            void* reserved = NULL;
            error = reserve_typed_value(&cursor, descriptor->layout.size, &reserved);
            if (error.status != BTSIG_OK) {
                return error;
            }
        }
        ++*count;
    }
}

static bool parse_args_valid(btsig_bytes payload, const btsig_ad_decoded_entry* entries, size_t entry_capacity,
                             const void* scratch, size_t scratch_size, const size_t* entry_count) {
    if (entry_count == NULL || invalid_span(payload.data, payload.size)) {
        return false;
    }
    if (entries == NULL && entry_capacity != 0) {
        return false;
    }
    return scratch != NULL || scratch_size == 0;
}

static btsig_error clear_scratch(void* scratch, size_t scratch_used) {
    if (scratch_used == 0) {
        return btsig_error_from_status(BTSIG_OK);
    }
    if (scratch == NULL) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    memset(scratch, 0, scratch_used);
    return btsig_error_from_status(BTSIG_OK);
}

static btsig_error decode_parsed_entry(btsig_ad_iterator* iterator, const btsig_context* context,
                                       btsig_ad_decoded_entry* entry, scratch_cursor* cursor) {
    btsig_ad_structure structure = {0};
    bool found = false;
    btsig_error error = btsig_ad_iter_next(iterator, &structure, &found);
    if (error.status != BTSIG_OK || !found) {
        return error.status == BTSIG_OK ? btsig_error_from_status(BTSIG_INVALID_ARGUMENT) : error;
    }
    entry->type = structure.type;
    entry->raw = structure.data;
    entry->descriptor = btsig_ad_type_descriptor(structure.type);
    entry->value = NULL;
    entry->value_size = 0;
    entry->error = btsig_error_from_status(BTSIG_OK);
    if (entry->descriptor == NULL) {
        entry->error = btsig_error_from_status(BTSIG_UNKNOWN_AD_TYPE);
        return btsig_error_from_status(BTSIG_OK);
    }
    entry->value_size = entry->descriptor->layout.size;
    error = reserve_typed_value(cursor, entry->value_size, &entry->value);
    if (error.status != BTSIG_OK) {
        return error;
    }
    entry->error = btsig_codec_decode(entry->descriptor, entry->raw, context, entry->value, entry->value_size);
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_ad_parse_payload(btsig_bytes payload, const btsig_context* context, btsig_ad_decoded_entry* entries,
                                   size_t entry_capacity, void* scratch, size_t scratch_size, size_t* entry_count) {
    if (!parse_args_valid(payload, entries, entry_capacity, scratch, scratch_size, entry_count)) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    if (entry_capacity > SIZE_MAX / sizeof(*entries)) {
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }
    size_t count = 0;
    size_t scratch_used = 0;
    btsig_error error = preflight(payload, entry_capacity, scratch, scratch_size, &count, &scratch_used);
    if (error.status != BTSIG_OK) {
        return error;
    }
    error = clear_scratch(scratch, scratch_used);
    if (error.status != BTSIG_OK) {
        return error;
    }
    scratch_cursor cursor = {(const uint8_t*)scratch, 0, scratch_size};
    btsig_ad_iterator iterator = {0};
    error = btsig_ad_iter_init(payload, &iterator);
    if (error.status != BTSIG_OK) {
        return error;
    }
    for (size_t index = 0; index < count; ++index) {
        error = decode_parsed_entry(&iterator, context, &entries[index], &cursor);
        if (error.status != BTSIG_OK) {
            return error;
        }
    }
    *entry_count = count;
    return btsig_error_from_status(BTSIG_OK);
}
