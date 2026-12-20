#include "btsig/array_contract.h"
#include "btsig/body_composition_feature.h"
#include "btsig/contact_status_8.h"
#include "btsig/cycling_power_feature.h"
#include "btsig/esl_address.h"
#include "btsig/glucose_feature.h"
#include "btsig/heart_rate_measurement.h"
#include "btsig/media_player_name.h"
#include "btsig/packed_contract.h"
#include "btsig/preferred_units.h"
#include "btsig/pushbutton_status_8.h"
#include "btsig/report_map.h"
#include "btsig/weight_scale_feature.h"
#include "btsig/wide_contract.h"

// Keep the emitted private descriptor visible for malformed-descriptor checks.
#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "packed_contract.c"

typedef struct FeatureVector {
    uint8_t wire[4];
    unsigned flags;
    unsigned weight;
    unsigned height;
    unsigned reserved;
} FeatureVector;

// YAML: BCF bits 0-10, 11-14, 15-17, 18-31; WSF bits 0-2, 3-6, 7-9, 10-31.
// Adopted BCS 1.0.1 line 310 and WSS 1.0.1 line 305 independently identify the
// resolution spans.
static const FeatureVector body_vectors[] = {
    {{0, 0, 0, 0}, 0, 0, 0, 0},
    {{0xFF, 0xBF, 0xFD, 0xFF}, 0x7FF, 7, 3, 0x3FFF},
    {{0x01, 0xAA, 0xA8, 0xAA}, 0x201, 5, 1, 0x2AAA},
};
static const FeatureVector weight_vectors[] = {
    {{0, 0, 0, 0}, 0, 0, 0, 0},
    {{0xBF, 0xFD, 0xFF, 0xFF}, 7, 7, 3, 0x3FFFFF},
    {{0xAA, 0xA8, 0xAA, 0xAA}, 2, 5, 1, 0x2AAAAA},
};

#define CHECK_RESOLUTION_FEATURE(name, vectors)                                                                        \
    do {                                                                                                               \
        for (size_t index = 0; index < sizeof(vectors) / sizeof((vectors)[0]); ++index) {                              \
            const FeatureVector* vector = &(vectors)[index];                                                           \
            btsig_##name value = {0};                                                                                  \
            assert(btsig_decode_##name((btsig_bytes){vector->wire, 4}, NULL, &value).status == BTSIG_OK);              \
            assert((unsigned)value.name == vector->flags);                                                             \
            assert((unsigned)value.weight_measurement_resolution == vector->weight);                                   \
            assert((unsigned)value.height_measurement_resolution == vector->height);                                   \
            assert(value.name##_reserved == vector->reserved);                                                         \
            uint8_t encoded[4] = {0};                                                                                  \
            size_t written = 99;                                                                                       \
            assert(btsig_encode_##name(BTSIG_OK, &value, encoded, sizeof encoded, &written).status == BTSIG_OK);       \
            assert(written == 4 && memcmp(encoded, vector->wire, 4) == 0);                                             \
        }                                                                                                              \
        btsig_##name value;                                                                                            \
        memset(&value, 0xA5, sizeof value);                                                                            \
        const btsig_##name before = value;                                                                             \
        const uint8_t short_wire[3] = {0};                                                                             \
        assert(btsig_decode_##name((btsig_bytes){short_wire, 3}, NULL, &value).status == BTSIG_INSUFFICIENT_DATA);     \
        assert(memcmp(&value, &before, sizeof value) == 0);                                                            \
        const uint8_t zero_wire[4] = {0};                                                                              \
        assert(btsig_decode_##name((btsig_bytes){zero_wire, 4}, NULL, &value).status == BTSIG_OK);                     \
        value.weight_measurement_resolution = 8;                                                                       \
        uint8_t encoded[4] = {0xA5, 0xA5, 0xA5, 0xA5};                                                                 \
        const uint8_t output_before[4] = {0xA5, 0xA5, 0xA5, 0xA5};                                                     \
        size_t written = 99;                                                                                           \
        assert(btsig_encode_##name(BTSIG_OK, &value, encoded, 4, &written).status == BTSIG_OUT_OF_RANGE);              \
        assert(written == 99 && memcmp(encoded, output_before, 4) == 0);                                               \
        value.weight_measurement_resolution = 0;                                                                       \
        value.height_measurement_resolution = 4;                                                                       \
        assert(btsig_encode_##name(BTSIG_OK, &value, encoded, 4, &written).status == BTSIG_OUT_OF_RANGE);              \
        assert(written == 99 && memcmp(encoded, output_before, 4) == 0);                                               \
    } while (0)

static void check_resolution_features(void) {
    CHECK_RESOLUTION_FEATURE(body_composition_feature, body_vectors);
    CHECK_RESOLUTION_FEATURE(weight_scale_feature, weight_vectors);
    btsig_body_composition_feature body;
    memset(&body, 0xA5, sizeof body);
    const btsig_body_composition_feature body_before = body;
    const uint8_t invalid_weight[4] = {0, 0x40, 0, 0};
    const uint8_t invalid_height[4] = {0, 0, 2, 0};
    assert(btsig_decode_body_composition_feature((btsig_bytes){invalid_weight, 4}, NULL, &body).status ==
           BTSIG_OUT_OF_RANGE);
    assert(memcmp(&body, &body_before, sizeof body) == 0);
    assert(btsig_decode_body_composition_feature((btsig_bytes){invalid_height, 4}, NULL, &body).status ==
           BTSIG_OUT_OF_RANGE);
    assert(memcmp(&body, &body_before, sizeof body) == 0);
    btsig_weight_scale_feature weight;
    memset(&weight, 0xA5, sizeof weight);
    const btsig_weight_scale_feature weight_before = weight;
    const uint8_t invalid_weight_scale[4] = {0x40, 0, 0, 0};
    const uint8_t invalid_height_scale[4] = {0, 2, 0, 0};
    assert(btsig_decode_weight_scale_feature((btsig_bytes){invalid_weight_scale, 4}, NULL, &weight).status ==
           BTSIG_OUT_OF_RANGE);
    assert(memcmp(&weight, &weight_before, sizeof weight) == 0);
    assert(btsig_decode_weight_scale_feature((btsig_bytes){invalid_height_scale, 4}, NULL, &weight).status ==
           BTSIG_OUT_OF_RANGE);
    assert(memcmp(&weight, &weight_before, sizeof weight) == 0);
}

static void check_cycling(void) {
    // YAML bits 20-21; adopted CPS 1.1.1 lines 284-287 identify codes 01 and 10.
    const uint8_t vectors[][4] = {{0, 0, 0, 0}, {0xFF, 0xFF, 0xFF, 0xFF}, {0x55, 0x55, 0xA5, 0xAA}};
    const unsigned flags[] = {0, 0xFFFFF, 0x55555};
    const unsigned codes[] = {0, 3, 2};
    const unsigned reserved[] = {0, 0x3FF, 0x2AA};
    for (size_t index = 0; index < 3; ++index) {
        btsig_cycling_power_feature value = {0};
        assert(btsig_decode_cycling_power_feature((btsig_bytes){vectors[index], 4}, NULL, &value).status == BTSIG_OK);
        assert((unsigned)value.cycling_power_feature == flags[index]);
        assert((unsigned)value.distributed_system_support == codes[index]);
        assert(value.cycling_power_feature_reserved == reserved[index]);
        uint8_t encoded[4] = {0};
        size_t written = 99;
        assert(btsig_encode_cycling_power_feature(BTSIG_OK, &value, encoded, 4, &written).status == BTSIG_OK);
        assert(written == 4 && memcmp(encoded, vectors[index], 4) == 0);
    }
    btsig_cycling_power_feature value;
    memset(&value, 0xA5, sizeof value);
    const btsig_cycling_power_feature before = value;
    assert(btsig_decode_cycling_power_feature((btsig_bytes){vectors[0], 3}, NULL, &value).status ==
           BTSIG_INSUFFICIENT_DATA);
    assert(memcmp(&value, &before, sizeof value) == 0);
    assert(btsig_decode_cycling_power_feature((btsig_bytes){vectors[0], 4}, NULL, &value).status == BTSIG_OK);
    value.distributed_system_support = 4;
    uint8_t output[4] = {0xA5, 0xA5, 0xA5, 0xA5};
    const uint8_t unchanged[4] = {0xA5, 0xA5, 0xA5, 0xA5};
    size_t written = 99;
    assert(btsig_encode_cycling_power_feature(BTSIG_OK, &value, output, 4, &written).status == BTSIG_OUT_OF_RANGE);
    assert(written == 99 && memcmp(output, unchanged, 4) == 0);
}

static void check_abstract(void) {
    const uint8_t wire[] = {0x42, 0xAB, 0x80};
    btsig_packed_contract value = {0};
    assert(btsig_decode_packed_contract((btsig_bytes){wire, 3}, NULL, &value).status == BTSIG_OK);
    assert(value.head == 0x42 && value.word == 1 && value.mode == 5 && value.word_reserved == 10 && value.tail == -128);
    uint8_t output[3] = {0};
    size_t written = 99;
    assert(btsig_encode_packed_contract(BTSIG_OK, &value, output, 3, &written).status == BTSIG_OK);
    assert(written == 3 && memcmp(output, wire, 3) == 0);
    value.mode = 1;
    memset(output, 0xA5, 3);
    const uint8_t unchanged[3] = {0xA5, 0xA5, 0xA5};
    written = 99;
    assert(btsig_encode_packed_contract(BTSIG_OK, &value, output, 3, &written).status == BTSIG_OUT_OF_RANGE);
    assert(written == 99 && memcmp(output, unchanged, 3) == 0);
    value.mode = 5;
    value.word = 2;
    assert(btsig_encode_packed_contract(BTSIG_OK, &value, output, 3, &written).status == BTSIG_OUT_OF_RANGE);
    assert(written == 99 && memcmp(output, unchanged, 3) == 0);
    value.word = 1;
    value.word_reserved = 16;
    assert(btsig_encode_packed_contract(BTSIG_OK, &value, output, 3, &written).status == BTSIG_OUT_OF_RANGE);
    assert(written == 99 && memcmp(output, unchanged, 3) == 0);
    value.word_reserved = 10;
    assert(btsig_encode_packed_contract(BTSIG_OK, &value, output, 0, NULL).status == BTSIG_INVALID_ARGUMENT);
    assert(memcmp(output, unchanged, 3) == 0);
    value.mode = 5;
    assert(btsig_encode_packed_contract(BTSIG_OK, &value, output, 2, &written).status == BTSIG_BUFFER_TOO_SMALL);
    assert(written == 99 && memcmp(output, unchanged, 3) == 0);
    const uint8_t bad_wire[] = {0x42, 0xA3, 0x80};
    const btsig_packed_contract before = value;
    assert(btsig_decode_packed_contract((btsig_bytes){bad_wire, 3}, NULL, &value).status == BTSIG_OUT_OF_RANGE);
    assert(memcmp(&value, &before, sizeof value) == 0);

    // Move the slice of row 2 to bit 0 so that it overlaps the slice before it.
    uint8_t concern_data[sizeof packed_contract_concern_data];
    memcpy(concern_data, packed_contract_concern_data, sizeof concern_data);
    const btsig_field_row* row = &packed_contract_fields[2];
    static const uint8_t lower_concern_octets[] = {16, 8, 3, 2, 4, 4, 2};
    size_t slice_at = row->concern_data_offset;
    for (size_t bit = 0; bit < sizeof lower_concern_octets; ++bit) {
        if ((row->concerns & (1U << bit)) != 0U) {
            slice_at += lower_concern_octets[bit];
        }
    }
    assert((row->concerns & BTSIG_CONCERN_SLICE) != 0U);
    concern_data[slice_at] = 0;
    btsig_characteristic_descriptor descriptor = packed_contract_descriptor;
    descriptor.tables.concern_data = concern_data;
    assert(btsig_codec_decode(&descriptor, (btsig_bytes){wire, 3}, NULL, &value, sizeof value).status ==
           BTSIG_INVALID_ARGUMENT);
    assert(memcmp(&value, &before, sizeof value) == 0);
}

static void check_wide(void) {
    const uint8_t wire[] = {0xEF, 0xCD, 0xAB, 0x89, 0xAB, 0xAA, 0x5A};
    btsig_wide_contract value = {0};
    assert(btsig_decode_wide_contract((btsig_bytes){wire, 7}, NULL, &value).status == BTSIG_OK);
    assert(value.payload == UINT32_C(0x89ABCDEF) && value.word == (UINT64_C(1) << 32) && value.reserved == 0x5555 &&
           value.head == 0x5A);
    uint8_t output[7] = {0};
    size_t written = 99;
    assert(btsig_encode_wide_contract(BTSIG_OK, &value, output, 7, &written).status == BTSIG_OK);
    assert(written == 7 && memcmp(output, wire, 7) == 0);
    value.payload = UINT32_MAX;
    value.reserved = 0x7FFF;
    const uint8_t maximum[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x5A};
    assert(btsig_encode_wide_contract(BTSIG_OK, &value, output, 7, &written).status == BTSIG_OK);
    assert(memcmp(output, maximum, 7) == 0);
    assert(btsig_decode_wide_contract((btsig_bytes){maximum, 7}, NULL, &value).status == BTSIG_OK);
    assert(value.payload == UINT32_MAX && value.reserved == 0x7FFF);
}

static void check_existing_rfu(void) {
    const uint8_t wire[] = {0xFF, 0xFF};
    btsig_glucose_feature value = {0};
    assert(btsig_decode_glucose_feature((btsig_bytes){wire, 2}, NULL, &value).status == BTSIG_OK);
    assert(value.glucose_feature == 0x7FF && value.glucose_feature_reserved == 31);
    uint8_t output[2] = {0};
    size_t written = 99;
    assert(btsig_encode_glucose_feature(BTSIG_OK, &value, output, 2, &written).status == BTSIG_OK);
    assert(written == 2 && memcmp(output, wire, 2) == 0);
}

static void check_status_tables(void) {
    for (unsigned raw = 0; raw < 256; ++raw) {
        uint8_t wire = (uint8_t)raw;
        uint8_t output = 0;
        size_t written = 0;
        btsig_contact_status_8 contact;
        btsig_pushbutton_status_8 button;
        assert(btsig_decode_contact_status_8((btsig_bytes){&wire, 1}, NULL, &contact).status == BTSIG_OK);
        assert(btsig_decode_pushbutton_status_8((btsig_bytes){&wire, 1}, NULL, &button).status == BTSIG_OK);
#define CONTACT(n) assert((unsigned)contact.contact_##n##_status == ((raw >> n) & 1u))
        CONTACT(0);
        CONTACT(1);
        CONTACT(2);
        CONTACT(3);
        CONTACT(4);
        CONTACT(5);
        CONTACT(6);
        CONTACT(7);
#undef CONTACT
#define BUTTON(n) assert((unsigned)button.button_##n##_status == ((raw >> (2 * n)) & 3u))
        BUTTON(0);
        BUTTON(1);
        BUTTON(2);
        BUTTON(3);
#undef BUTTON
        assert(btsig_encode_contact_status_8(BTSIG_OK, &contact, &output, 1, &written).status == BTSIG_OK);
        assert(written == 1 && output == wire);
        assert(btsig_encode_pushbutton_status_8(BTSIG_OK, &button, &output, 1, &written).status == BTSIG_OK);
        assert(written == 1 && output == wire);
    }
}

static void check_esl_address(void) {
    uint8_t wire[2] = {0x42, 0x7F};
    btsig_esl_address value = {0};
    assert(btsig_decode_esl_address((btsig_bytes){wire, 2}, NULL, &value).status == BTSIG_OK);
    assert(value.esl_id == 0x42 && value.group_id == 127 && value.rfu == 0);
    uint8_t out[2] = {0};
    size_t written = 0;
    assert(btsig_encode_esl_address(BTSIG_OK, &value, out, 2, &written).status == BTSIG_OK);
    assert(written == 2 && memcmp(wire, out, 2) == 0);
    value.group_id = 128;
    assert(btsig_encode_esl_address(BTSIG_OK, &value, out, 2, &written).status == BTSIG_OUT_OF_RANGE);
    wire[1] = 0x80;
    assert(btsig_decode_esl_address((btsig_bytes){wire, 2}, NULL, &value).status == BTSIG_OUT_OF_RANGE);
}

int main(void) {
    const uint8_t text[] = {0xC3, 0xA9, 0, 'x'};
    btsig_media_player_name name;
    btsig_report_map bytes;
    assert(btsig_decode_media_player_name((btsig_bytes){text, sizeof text}, NULL, &name).status == BTSIG_OK);
    assert(btsig_decode_report_map((btsig_bytes){text, sizeof text}, NULL, &bytes).status == BTSIG_OK);
    assert(name.media_player_name.size == sizeof text && bytes.report_map.count == sizeof text);
    uint8_t copy[sizeof text];
    size_t copied;
    assert(btsig_encode_media_player_name(BTSIG_OK, &name, copy, sizeof copy, &copied).status == BTSIG_OK);
    assert(copied == sizeof text && memcmp(copy, text, sizeof text) == 0);
    memset(copy, 0, sizeof copy);
    assert(btsig_encode_report_map(BTSIG_OK, &bytes, copy, sizeof copy - 1, &copied).status == BTSIG_BUFFER_TOO_SMALL);
    assert(btsig_encode_report_map(BTSIG_OK, &bytes, copy, sizeof copy, &copied).status == BTSIG_OK);
    assert(copied == sizeof text && memcmp(copy, text, sizeof text) == 0);
    btsig_heart_rate_measurement hr;
    const uint8_t heart[] = {0x10, 72, 0x34, 0x12};
    assert(btsig_decode_heart_rate_measurement((btsig_bytes){heart, sizeof heart}, NULL, &hr).status == BTSIG_OK);
    assert(hr.rr_interval.count == 1 && hr.rr_interval.data[0] == 0x1234);
    const uint8_t heart_without_rr[] = {0, 72};
    assert(btsig_decode_heart_rate_measurement((btsig_bytes){heart_without_rr, 2}, NULL, &hr).status == BTSIG_OK);
    assert(hr.rr_interval.count == 0);
    uint8_t binary[513] = {0x00, 0xFF, 0x80};
    btsig_report_map map;
    assert(btsig_decode_report_map((btsig_bytes){NULL, 0}, NULL, &map).status == BTSIG_OK && map.report_map.count == 0);
    assert(btsig_decode_report_map((btsig_bytes){binary, 512}, NULL, &map).status == BTSIG_OK);
    assert(map.report_map.count == 512 && memcmp(map.report_map.data, binary, 512) == 0);
    assert(btsig_decode_report_map((btsig_bytes){binary, 513}, NULL, &map).status == BTSIG_LENGTH_MISMATCH);
    btsig_preferred_units units;
    assert(btsig_decode_preferred_units((btsig_bytes){NULL, 0}, NULL, &units).status == BTSIG_LENGTH_MISMATCH);
    const uint8_t sequence[] = {1, 0x78, 0x56, 0x34, 0x12, 0xFE, 0xFF};
    btsig_array_contract a;
    assert(btsig_decode_array_contract((btsig_bytes){sequence, 7}, NULL, &a).status == BTSIG_OK);
    assert(a.count == 1 && a.codes.count == 1 && a.codes.data[0] == 0x12345678);
    assert(a.values.count == 1 && a.values.data[0] == -2);
    uint8_t encoded[7];
    size_t length;
    assert(btsig_encode_array_contract(BTSIG_OK, &a, encoded, sizeof encoded, &length).status == BTSIG_OK);
    assert(length == 7 && memcmp(encoded, sequence, 7) == 0);
    a.count = 2;
    assert(btsig_encode_array_contract(BTSIG_OK, &a, encoded, sizeof encoded, &length).status == BTSIG_LENGTH_MISMATCH);
    assert(btsig_decode_array_contract((btsig_bytes){sequence, 4}, NULL, &a).status == BTSIG_INSUFFICIENT_DATA);
    assert(btsig_decode_array_contract((btsig_bytes){sequence, 6}, NULL, &a).status == BTSIG_LENGTH_MISMATCH);
    check_esl_address();
    check_status_tables();
    check_resolution_features();
    check_cycling();
    check_abstract();
    check_wide();
    check_existing_rfu();
    puts("packed generated integration: OK");
    return 0;
}
