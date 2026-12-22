#include <stdint.h>

#include "internal.h"

FieldRefs codec_field_refs(const btsig_characteristic_descriptor* descriptor, const btsig_field_descriptor* field) {
    FieldRefs refs = {0};
    const btsig_tables* tables = &descriptor->tables;
    if (tables->text != NULL) {
        refs.name = tables->text + field->text.name_offset;
    }
    if (field->limits.sentinels.count != 0 && tables->sentinels != NULL) {
        refs.sentinels = tables->sentinels + field->limits.sentinels.offset;
    }
    if (field->limits.allowed.count != 0 && tables->allowed != NULL) {
        refs.allowed = tables->allowed + field->limits.allowed.offset;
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

const btsig_sentinel* codec_find_sentinel_by_meaning(const btsig_sentinel* sentinels, uint16_t count,
                                                     btsig_sentinel_meaning meaning) {
    if (count != 0 && sentinels == NULL) {
        return NULL;
    }
    for (uint16_t index = 0; index < count; ++index) {
        if (sentinels[index].meaning == meaning) {
            return &sentinels[index];
        }
    }
    return NULL;
}

btsig_status codec_sentinel_status(btsig_sentinel_meaning meaning) {
    if (meaning == BTSIG_SENTINEL_NOT_KNOWN) {
        return BTSIG_NOT_KNOWN;
    }
    if (meaning == BTSIG_SENTINEL_NOT_VALID) {
        return BTSIG_NOT_VALID;
    }
    if (meaning == BTSIG_SENTINEL_NOT_CONFIGURED) {
        return BTSIG_NOT_CONFIGURED;
    }
    if (meaning == BTSIG_SENTINEL_OR_GREATER) {
        return BTSIG_OR_GREATER;
    }
    if (meaning == BTSIG_SENTINEL_NOT_AVAILABLE) {
        return BTSIG_NOT_AVAILABLE;
    }
    return BTSIG_INVALID_ARGUMENT;
}

bool codec_is_sentinel_status(btsig_status status) {
    return status == BTSIG_NOT_KNOWN || status == BTSIG_NOT_VALID || status == BTSIG_NOT_CONFIGURED ||
           status == BTSIG_OR_GREATER || status == BTSIG_NOT_AVAILABLE;
}

bool codec_status_to_sentinel_meaning(btsig_status status, btsig_sentinel_meaning* meaning) {
    if (meaning == NULL) {
        return false;
    }
    if (status == BTSIG_NOT_KNOWN) {
        *meaning = BTSIG_SENTINEL_NOT_KNOWN;
        return true;
    }
    if (status == BTSIG_NOT_VALID) {
        *meaning = BTSIG_SENTINEL_NOT_VALID;
        return true;
    }
    if (status == BTSIG_NOT_CONFIGURED) {
        *meaning = BTSIG_SENTINEL_NOT_CONFIGURED;
        return true;
    }
    if (status == BTSIG_OR_GREATER) {
        *meaning = BTSIG_SENTINEL_OR_GREATER;
        return true;
    }
    if (status == BTSIG_NOT_AVAILABLE) {
        *meaning = BTSIG_SENTINEL_NOT_AVAILABLE;
        return true;
    }
    return false;
}

bool codec_row_present(const btsig_field_descriptor* field, int64_t leading_raw) {
    if (field->presence_codes != 0) {
        if (leading_raw < 0 || leading_raw > PRESENCE_CODE_MAX) {
            return false;
        }
        return (field->presence_codes & (uint16_t)(1U << leading_raw)) != 0;
    }
    return codec_present(field->wire.presence, leading_raw);
}

static bool in_range(int64_t raw, const btsig_field_descriptor* field) {
    return raw >= field->limits.raw_minimum && raw <= field->limits.raw_maximum;
}

bool codec_value_accepted(int64_t raw, const btsig_field_descriptor* field, const int64_t* allowed) {
    if (!in_range(raw, field)) {
        return false;
    }
    if (field->limits.flag_mask != 0) {
        if (raw < 0) {
            return false;
        }
        const uint64_t bits = (uint64_t)raw;
        return (bits & ~field->limits.flag_mask) == 0U;
    }
    if (field->limits.allowed.count == 0) {
        return true;
    }
    if (allowed == NULL) {
        return false;
    }
    for (uint16_t index = 0; index < field->limits.allowed.count; ++index) {
        if (allowed[index] == raw) {
            return true;
        }
    }
    return false;
}

bool codec_present(uint8_t presence, int64_t leading_raw) {
    if (presence == BTSIG_PRESENT_ALWAYS) {
        return true;
    }
    const bool bit_set = (((uint64_t)leading_raw >> (presence & BTSIG_PRESENT_BIT_MASK)) & 1U) != 0;
    return bit_set != ((presence & BTSIG_PRESENT_WHEN_CLEAR) != 0);
}

static uint8_t sentinel_meaning_mask(const btsig_sentinel* sentinels, uint16_t count) {
    uint8_t mask = 0;
    for (uint16_t index = 0; index < count; ++index) {
        const unsigned meaning = (unsigned)sentinels[index].meaning;
        if (meaning <= BTSIG_SENTINEL_OR_GREATER) {
            mask = (uint8_t)(mask | (uint8_t)(1U << meaning));
        }
    }
    return mask;
}

bool codec_sentinel_meaning_unique(const btsig_characteristic_descriptor* descriptor, btsig_sentinel_meaning meaning) {
    if (descriptor == NULL || descriptor->tables.fields == NULL) {
        return false;
    }
    size_t matches = 0;
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        btsig_field_descriptor field;
        if (!codec_field_load(descriptor, index, &field)) {
            continue;
        }
        const FieldRefs refs = codec_field_refs(descriptor, &field);
        if (codec_find_sentinel_by_meaning(refs.sentinels, field.limits.sentinels.count, meaning) == NULL) {
            continue;
        }
        matches++;
        if (matches > 1) {
            return false;
        }
    }
    return matches == 1;
}

bool codec_sentinel_encode_needs_value(const btsig_characteristic_descriptor* descriptor) {
    if (descriptor == NULL || descriptor->tables.fields == NULL) {
        return false;
    }
    uint8_t schema_mask = 0;
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        btsig_field_descriptor field;
        if (!codec_field_load(descriptor, index, &field)) {
            continue;
        }
        const FieldRefs refs = codec_field_refs(descriptor, &field);
        if (field.limits.sentinels.count != 0 && refs.sentinels == NULL) {
            continue;
        }
        schema_mask = (uint8_t)(schema_mask | sentinel_meaning_mask(refs.sentinels, field.limits.sentinels.count));
    }
    if (schema_mask == 0) {
        return false;
    }
    for (size_t index = 0; index < descriptor->layout.field_count; ++index) {
        btsig_field_descriptor field;
        if (!codec_field_load(descriptor, index, &field) || field.wire.bit_width != 0) {
            continue;
        }
        const FieldRefs refs = codec_field_refs(descriptor, &field);
        if (field.limits.sentinels.count != 0 && refs.sentinels == NULL) {
            return true;
        }
        const uint8_t declared = sentinel_meaning_mask(refs.sentinels, field.limits.sentinels.count);
        if ((schema_mask & (uint8_t)~declared) != 0) {
            return true;
        }
    }
    return false;
}
