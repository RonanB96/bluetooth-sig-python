#include "btsig/advertising/advertising.h"

#include "btsig/ad/ad_types.h"
#include "btsig/codec/codec.h"

#include <stddef.h>

btsig_error btsig_ad_iter_init(btsig_bytes payload, btsig_ad_iterator* iterator) {
    if (iterator == NULL || (payload.data == NULL && payload.size != 0)) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    iterator->remaining = payload;
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_ad_iter_next(btsig_ad_iterator* iterator, btsig_ad_structure* structure, bool* found) {
    if (iterator == NULL || structure == NULL || found == NULL ||
        (iterator->remaining.data == NULL && iterator->remaining.size != 0)) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    *found = false;
    if (iterator->remaining.size == 0) {
        return btsig_error_from_status(BTSIG_OK);
    }
    const uint8_t length = iterator->remaining.data[0];
    if (length == 0) {
        iterator->remaining = (btsig_bytes){0};
        return btsig_error_from_status(BTSIG_OK);
    }
    if ((size_t)length > iterator->remaining.size - 1) {
        return btsig_error_from_status(BTSIG_INSUFFICIENT_DATA);
    }
    structure->type = iterator->remaining.data[1];
    structure->data = (btsig_bytes){iterator->remaining.data + 2, (size_t)length - 1};
    iterator->remaining.data += (size_t)length + 1;
    iterator->remaining.size -= (size_t)length + 1;
    *found = true;
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_ad_decode_payload(uint8_t type, btsig_bytes payload, const btsig_context* context, void* value,
                                    size_t value_size) {
    const btsig_schema_descriptor* descriptor = btsig_ad_type_descriptor(type);
    if (descriptor == NULL || descriptor->identity.ad_type != type) {
        return btsig_error_from_status(BTSIG_UNKNOWN_AD_TYPE);
    }
    return btsig_codec_decode(descriptor, payload, context, value, value_size);
}
