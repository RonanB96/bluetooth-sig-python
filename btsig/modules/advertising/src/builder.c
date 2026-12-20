#include "btsig/advertising/builder.h"

#include "btsig/ad/ad_types.h"
#include "btsig/codec/codec.h"

#include <string.h>

enum { BTSIG_AD_MAX_VALUE_OCTETS = 254 };

static btsig_error append_staged(btsig_ad_builder* builder, uint8_t type, const uint8_t* value, size_t size) {
    if (size > BTSIG_AD_MAX_VALUE_OCTETS) {
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }
    const size_t structure_size = size + 2U;
    if (builder->offset > builder->capacity || structure_size > builder->capacity - builder->offset) {
        return btsig_error_from_status(BTSIG_BUFFER_TOO_SMALL);
    }
    builder->output[builder->offset] = (uint8_t)(size + 1U);
    builder->output[builder->offset + 1U] = type;
    if (size != 0) {
        memcpy(builder->output + builder->offset + 2U, value, size);
    }
    builder->offset += structure_size;
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_ad_builder_init(uint8_t* output, size_t capacity, btsig_ad_builder* builder) {
    if (builder == NULL || (output == NULL && capacity != 0)) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    builder->output = output;
    builder->capacity = capacity;
    builder->offset = 0;
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_ad_builder_append_typed(btsig_ad_builder* builder, uint8_t type, const void* value,
                                          size_t value_size) {
    if (builder == NULL || value == NULL || (builder->output == NULL && builder->capacity != 0) ||
        builder->offset > builder->capacity) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    const btsig_schema_descriptor* descriptor = btsig_ad_type_descriptor(type);
    if (descriptor == NULL || descriptor->identity.ad_type != type) {
        return btsig_error_from_status(BTSIG_UNKNOWN_AD_TYPE);
    }
    uint8_t staged[BTSIG_AD_MAX_VALUE_OCTETS] = {0};
    size_t encoded_size = 0;
    btsig_error error =
        btsig_codec_encode(descriptor, BTSIG_OK, value, value_size, staged, sizeof staged, &encoded_size);
    if (error.status != BTSIG_OK) {
        return error;
    }
    return append_staged(builder, type, staged, encoded_size);
}

btsig_error btsig_ad_builder_append_raw(btsig_ad_builder* builder, btsig_ad_structure structure) {
    if (builder == NULL || (builder->output == NULL && builder->capacity != 0) ||
        (structure.data.data == NULL && structure.data.size != 0) || builder->offset > builder->capacity) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    return append_staged(builder, structure.type, structure.data.data, structure.data.size);
}

btsig_error btsig_ad_builder_finish(const btsig_ad_builder* builder, bool terminate, size_t* written) {
    if (builder == NULL || written == NULL || (builder->output == NULL && builder->capacity != 0) ||
        builder->offset > builder->capacity) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    const size_t final_size = builder->offset + (terminate ? 1U : 0U);
    if (final_size > builder->capacity) {
        return btsig_error_from_status(BTSIG_BUFFER_TOO_SMALL);
    }
    if (terminate) {
        builder->output[builder->offset] = 0;
    }
    *written = final_size;
    return btsig_error_from_status(BTSIG_OK);
}
