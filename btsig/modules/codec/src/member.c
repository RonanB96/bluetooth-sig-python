#include "btsig/types/scalar.h"
#include "btsig/types/uint128.h"
#include "btsig/types/utf8_text.h"
#include "btsig/types/uuid.h"
#include "btsig/wire/word.h"

#include <string.h>

#include "internal.h"

static size_t member_size(btsig_value_kind kind) {
    switch (kind) {
    case BTSIG_VALUE_UINT8:
        return sizeof(uint8_t);
    case BTSIG_VALUE_SINT8:
        return sizeof(int8_t);
    case BTSIG_VALUE_UINT16:
        return sizeof(uint16_t);
    case BTSIG_VALUE_SINT16:
        return sizeof(int16_t);
    case BTSIG_VALUE_UINT32:
        return sizeof(uint32_t);
    case BTSIG_VALUE_SINT32:
        return sizeof(int32_t);
    case BTSIG_VALUE_UINT64:
        return sizeof(uint64_t);
    case BTSIG_VALUE_DOUBLE:
        return sizeof(double);
    case BTSIG_VALUE_UTF8:
        return 0;
    case BTSIG_VALUE_UUID:
        return sizeof(btsig_uuid);
    case BTSIG_VALUE_UINT128:
        return BTSIG_UINT128_OCTETS;
    case BTSIG_VALUE_SCALAR:
        return sizeof(btsig_scalar_value);
    }
    return 0;
}

static size_t member_alignment(btsig_value_kind kind) {
    switch (kind) {
    case BTSIG_VALUE_UINT8:
    case BTSIG_VALUE_SINT8:
    case BTSIG_VALUE_UINT128:
        return 1;
    case BTSIG_VALUE_UINT16:
    case BTSIG_VALUE_SINT16:
        return 2;
    case BTSIG_VALUE_UINT32:
    case BTSIG_VALUE_SINT32:
        return 4;
    case BTSIG_VALUE_UINT64:
        return _Alignof(uint64_t);
    case BTSIG_VALUE_DOUBLE:
        return _Alignof(double);
    case BTSIG_VALUE_SCALAR:
        return _Alignof(btsig_scalar_value);
    case BTSIG_VALUE_UTF8:
    case BTSIG_VALUE_UUID:
        return 0;
    }
    return 0;
}

size_t codec_array_data_offset(const btsig_field_descriptor* field) {
    const size_t align = member_alignment(field->member.kind);
    return align == 0 ? 0 : (sizeof(uint16_t) + align - 1) / align * align;
}

size_t codec_array_element_size(const btsig_field_descriptor* field) {
    // C storage can be wider than the wire element, as with uint48 stored in uint64_t.
    return member_size(field->member.kind);
}

static size_t member_bytes(const btsig_field_descriptor* field) {
    if (field->wire.array_capacity) {
        return codec_array_data_offset(field) + member_size(field->member.kind) * (size_t)field->wire.array_capacity;
    }
    if (field->wire.type == BTSIG_WIRE_UTF8) {
        if (field->wire.utf8_capacity == 0) {
            return 0;
        }
        return btsig_stored_utf8_bytes(field->wire.utf8_capacity);
    }
    return member_size(field->member.kind);
}

bool codec_member_fits(const btsig_field_descriptor* field, size_t struct_size) {
    const size_t size = member_bytes(field);
    return size != 0 && field->member.offset <= struct_size && size <= struct_size - field->member.offset;
}

bool codec_member_storable(const btsig_field_descriptor* field) {
    switch (field->member.kind) {
    case BTSIG_VALUE_UINT8:
    case BTSIG_VALUE_UINT16:
    case BTSIG_VALUE_UINT32:
    case BTSIG_VALUE_UINT64:
    case BTSIG_VALUE_SINT8:
    case BTSIG_VALUE_SINT16:
    case BTSIG_VALUE_SINT32:
    case BTSIG_VALUE_DOUBLE:
        return true;
    case BTSIG_VALUE_UTF8:
    case BTSIG_VALUE_UUID:
        return false;
    case BTSIG_VALUE_UINT128:
    case BTSIG_VALUE_SCALAR:
        return true;
    }
    return false;
}

static bool store_typed(uint8_t* address, btsig_value_kind kind, const btsig_field_descriptor* field, int64_t raw) {
    switch (kind) {
    case BTSIG_VALUE_UINT8: {
        const uint8_t stored = (uint8_t)raw;
        memcpy(address, &stored, sizeof stored);
        return true;
    }
    case BTSIG_VALUE_UINT16: {
        const uint16_t stored = (uint16_t)raw;
        memcpy(address, &stored, sizeof stored);
        return true;
    }
    case BTSIG_VALUE_UINT32: {
        const uint32_t stored = (uint32_t)raw;
        memcpy(address, &stored, sizeof stored);
        return true;
    }
    case BTSIG_VALUE_UINT64: {
        const uint64_t stored = (uint64_t)raw;
        memcpy(address, &stored, sizeof stored);
        return true;
    }
    case BTSIG_VALUE_SINT8: {
        const int8_t stored = (int8_t)raw;
        memcpy(address, &stored, sizeof stored);
        return true;
    }
    case BTSIG_VALUE_SINT16: {
        const int16_t stored = (int16_t)raw;
        memcpy(address, &stored, sizeof stored);
        return true;
    }
    case BTSIG_VALUE_SINT32: {
        const int32_t stored = (int32_t)raw;
        memcpy(address, &stored, sizeof stored);
        return true;
    }
    case BTSIG_VALUE_DOUBLE: {
        const double stored = codec_scale_raw(raw, field);
        memcpy(address, &stored, sizeof stored);
        return true;
    }
    case BTSIG_VALUE_UTF8:
    case BTSIG_VALUE_UUID:
    case BTSIG_VALUE_UINT128:
    case BTSIG_VALUE_SCALAR:
        return false;
    }
    return false;
}

bool codec_store_member(uint8_t* base, const btsig_field_descriptor* field, int64_t raw) {
    uint8_t* address = base + field->member.offset;
    if (field->member.kind != BTSIG_VALUE_SCALAR) {
        return store_typed(address, field->member.kind, field, raw);
    }
    btsig_scalar_value stored = {.kind = field->scalar_kind};
    uint8_t payload[sizeof stored.as] = {0};
    if (!store_typed(payload, field->scalar_kind, field, raw)) {
        return false;
    }
    memcpy(&stored.as, payload, sizeof stored.as);
    memcpy(address, &stored, sizeof stored);
    return true;
}

btsig_error codec_store_uint128(uint8_t* base, const btsig_field_descriptor* field, const btsig_uint128 value) {
    if (base == NULL || value == NULL || field->member.kind != BTSIG_VALUE_UINT128) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    memcpy(base + field->member.offset, value, BTSIG_UINT128_OCTETS);
    return codec_make_error(BTSIG_OK, NULL, (btsig_bytes){0});
}

btsig_error codec_load_uint128(const uint8_t* base, const btsig_field_descriptor* field, btsig_uint128 value) {
    if (base == NULL || value == NULL || field->member.kind != BTSIG_VALUE_UINT128) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    memcpy(value, base + field->member.offset, BTSIG_UINT128_OCTETS);
    return codec_make_error(BTSIG_OK, NULL, (btsig_bytes){0});
}

btsig_error codec_load_integer(const uint8_t* address, btsig_value_kind kind, int64_t* raw) {
    const btsig_error ok = codec_make_error(BTSIG_OK, NULL, (btsig_bytes){0});
    switch (kind) {
    case BTSIG_VALUE_UINT8: {
        uint8_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        *raw = stored;
        return ok;
    }
    case BTSIG_VALUE_UINT16: {
        uint16_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        *raw = stored;
        return ok;
    }
    case BTSIG_VALUE_UINT32: {
        uint32_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        *raw = stored;
        return ok;
    }
    case BTSIG_VALUE_UINT64: {
        uint64_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        if (stored > (uint64_t)INT64_MAX) {
            return codec_make_error(BTSIG_OUT_OF_RANGE, NULL, (btsig_bytes){0});
        }
        *raw = (int64_t)stored;
        return ok;
    }
    case BTSIG_VALUE_SINT8: {
        int8_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        *raw = stored;
        return ok;
    }
    case BTSIG_VALUE_SINT16: {
        int16_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        *raw = stored;
        return ok;
    }
    case BTSIG_VALUE_SINT32: {
        int32_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        *raw = stored;
        return ok;
    }
    case BTSIG_VALUE_DOUBLE:
    case BTSIG_VALUE_UTF8:
    case BTSIG_VALUE_UUID:
    case BTSIG_VALUE_UINT128:
    case BTSIG_VALUE_SCALAR:
        break;
    }
    return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
}

btsig_error codec_load_scalar(const uint8_t* base, const btsig_field_descriptor* field, int64_t* raw) {
    btsig_scalar_value stored = {0};
    if (base == NULL || raw == NULL || field->member.kind != BTSIG_VALUE_SCALAR) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    memcpy(&stored, base + field->member.offset, sizeof stored);
    if (stored.kind != field->scalar_kind) {
        return codec_make_error(BTSIG_OUT_OF_RANGE, NULL, (btsig_bytes){0});
    }
    if (stored.kind == BTSIG_VALUE_DOUBLE) {
        return codec_raw_from_scaled(stored.as.real, field, raw);
    }
    return codec_load_integer((const uint8_t*)&stored.as, stored.kind, raw);
}
