#include "internal.h"

FieldRefs codec_field_refs(const btsig_characteristic_descriptor* descriptor, const btsig_field_descriptor* field) {
    FieldRefs refs = {0};
    if (descriptor->text != NULL) {
        refs.name = descriptor->text + field->name_offset;
    }
    if (field->sentinel_count != 0 && descriptor->sentinels != NULL) {
        refs.sentinels = descriptor->sentinels + field->sentinel_offset;
    }
    if (field->allowed_count != 0 && descriptor->allowed != NULL) {
        refs.allowed = descriptor->allowed + field->allowed_offset;
    }
    return refs;
}

const btsig_sentinel* codec_find_sentinel(const btsig_sentinel* sentinels, uint16_t count, int64_t raw) {
    if (count != 0 && sentinels == NULL) {
        return NULL;
    }
    for (uint16_t index = 0; index < count; ++index) {
        if (sentinels[index].raw_value == raw) {
            return &sentinels[index];
        }
    }
    return NULL;
}

btsig_status codec_sentinel_status(uint8_t meaning) {
    if (meaning == BTSIG_SENTINEL_NOT_KNOWN) {
        return BTSIG_NOT_KNOWN;
    }
    return BTSIG_NOT_VALID;
}

static bool in_range(int64_t raw, const btsig_field_descriptor* field) {
    return raw >= field->raw_minimum && raw <= field->raw_maximum;
}

bool codec_value_accepted(int64_t raw, const btsig_field_descriptor* field, const int64_t* allowed) {
    if (!in_range(raw, field)) {
        return false;
    }
    if (field->flag_mask != 0) {
        if (raw < 0) {
            return false;
        }
        const uint64_t bits = (uint64_t)raw;
        return (bits & ~field->flag_mask) == 0U;
    }
    if (field->allowed_count == 0) {
        return true;
    }
    if (allowed == NULL) {
        return false;
    }
    for (uint16_t index = 0; index < field->allowed_count; ++index) {
        if (allowed[index] == raw) {
            return true;
        }
    }
    return false;
}
