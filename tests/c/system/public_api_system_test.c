#include "btsig/ad/ad_types.h"
#include "btsig/ad/appearance.h"
#include "btsig/ad/complete_list_of_128_bit_service_or_service_class_uuids.h"
#include "btsig/ad/complete_list_of_16_bit_service_or_service_class_uuids.h"
#include "btsig/ad/complete_list_of_32_bit_service_or_service_class_uuids.h"
#include "btsig/ad/complete_local_name.h"
#include "btsig/ad/flags.h"
#include "btsig/ad/manufacturer_specific_data.h"
#include "btsig/ad/service_data_128_bit_uuid.h"
#include "btsig/ad/service_data_16_bit_uuid.h"
#include "btsig/ad/service_data_32_bit_uuid.h"
#include "btsig/ad/shortened_local_name.h"
#include "btsig/ad/tx_power_level.h"
#include "btsig/advertising/advertising.h"
#include "btsig/advertising/builder.h"
#include "btsig/advertising/parsed.h"
#include "btsig/assigned_numbers/assigned_numbers.h"
#include "btsig/battery_level.h"
#include "btsig/imd_status.h"
#include "btsig/media_player_name.h"
#include "btsig/object_type.h"
#include "btsig/power.h"
#include "btsig/report_map.h"
#include "btsig/rsc_measurement.h"
#include "btsig/types/uuid.h"

#include <string.h>

#include "test_support.h"

size_t btsig_system_public_type_size(void);

static void test_public_headers_compile_with_public_status(void** state) {
    btsig_status public_status = BTSIG_OK;
    const btsig_error unknown_uuid = btsig_error_from_status(BTSIG_UNKNOWN_UUID);
    btsig_characteristic_descriptor compatibility = {.identity = {.uuid = 0x180D}};
    struct btsig_characteristic_descriptor tagged_compatibility = {.identity = {.uuid = 0x180F}};
    (void)state;
    assert_true(btsig_system_public_type_size() > 0);
    assert_int_equal(public_status, BTSIG_OK);
    assert_int_equal(unknown_uuid.status, BTSIG_UNKNOWN_UUID);
    assert_int_equal(compatibility.identity.uuid, 0x180D);
    assert_int_equal(tagged_compatibility.identity.uuid, 0x180F);
    assert_int_equal(BTSIG_CHARACTERISTIC_DESCRIPTOR_MAX_SIZE, BTSIG_SCHEMA_DESCRIPTOR_MAX_SIZE);
}

static void test_advertising_iterator_and_typed_decode(void** state) {
    const uint8_t payload[] = {0x02, 0x0A, 0xFC, 0x03, 0x19, 0x40, 0x00, 0};
    btsig_ad_iterator iterator = {0};
    btsig_ad_structure structure = {0};
    btsig_tx_power_level power = {0};
    btsig_appearance appearance = {0};
    bool found = false;
    (void)state;

    btsig_test_assert_error(btsig_ad_iter_init((btsig_bytes){payload, sizeof payload}, &iterator), BTSIG_OK);
    btsig_test_assert_error(btsig_ad_iter_next(&iterator, &structure, &found), BTSIG_OK);
    assert_true(found);
    assert_int_equal(structure.type, 0x0A);
    btsig_test_assert_error(btsig_ad_decode_payload(structure.type, structure.data, NULL, &power, sizeof(power)),
                            BTSIG_OK);
    assert_int_equal(power.tx_power_level, -4);

    btsig_test_assert_error(btsig_ad_iter_next(&iterator, &structure, &found), BTSIG_OK);
    assert_true(found);
    assert_int_equal(structure.type, 0x19);
    btsig_test_assert_error(
        btsig_ad_decode_payload(structure.type, structure.data, NULL, &appearance, sizeof(appearance)), BTSIG_OK);
    assert_int_equal(appearance.appearance, 0x0040);

    btsig_test_assert_error(btsig_ad_iter_next(&iterator, &structure, &found), BTSIG_OK);
    assert_false(found);
}

static void test_advertising_errors_are_explicit(void** state) {
    const uint8_t truncated[] = {0x02, 0x0A};
    const uint8_t unsupported[] = {0x0D, 0x18};
    btsig_ad_iterator iterator = {0};
    btsig_ad_structure structure = {0};
    btsig_tx_power_level power = {0};
    bool found = false;
    (void)state;

    btsig_test_assert_error(btsig_ad_iter_init((btsig_bytes){unsupported, sizeof unsupported}, NULL),
                            BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_ad_iter_init((btsig_bytes){NULL, 1}, &iterator), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_ad_iter_init((btsig_bytes){truncated, sizeof truncated}, &iterator), BTSIG_OK);
    btsig_test_assert_error(btsig_ad_iter_next(&iterator, NULL, &found), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_ad_iter_next(&iterator, &structure, &found), BTSIG_INSUFFICIENT_DATA);
    btsig_test_assert_error(
        btsig_ad_decode_payload(0x7F, (btsig_bytes){unsupported, sizeof unsupported}, NULL, &power, sizeof power),
        BTSIG_UNKNOWN_AD_TYPE);
    btsig_test_assert_error(btsig_ad_decode_payload(0x0A, (btsig_bytes){unsupported, 1}, NULL, NULL, sizeof power),
                            BTSIG_INVALID_ARGUMENT);
}

static void test_advertising_flags_and_local_name_round_trip(void** state) {
    static const uint8_t flag_values[] = {0x02, 0x04, 0x06, 0x1A};
    static const uint8_t local_names[][16] = {
        {'G', 'o', 'v', 'e', 'e', '_', 'H', '6', '0', '5', 'C', '_', '5', '4', '8', 'D'},
        {'z', 'a', 'p', 'p', 'i', '_', '3', '0', '1', '7', '9', '9', '4', '3'},
    };
    static const size_t local_name_sizes[] = {16, 14};
    static const uint8_t extension[] = {0x01, 0x01};
    static const uint8_t trailing_zero[] = {0x02, 0x00};
    static const uint8_t invalid_utf8[] = {0xC3};
    btsig_flags flags = {0};
    btsig_complete_local_name complete = {0};
    btsig_shortened_local_name shortened = {0};
    uint8_t encoded[32] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_ad_decode_flags((btsig_bytes){0}, NULL, &flags), BTSIG_OK);
    assert_false(btsig_ad_flags_test(&flags, BTSIG_AD_FLAGS_LE_LIMITED_DISCOVERABLE_MODE_BIT));
    for (size_t index = 0; index < sizeof flag_values; ++index) {
        btsig_test_assert_error(btsig_ad_decode_flags((btsig_bytes){&flag_values[index], 1}, NULL, &flags), BTSIG_OK);
        btsig_test_assert_error(btsig_ad_encode_flags(BTSIG_OK, &flags, encoded, sizeof encoded, &written), BTSIG_OK);
        assert_int_equal(written, 1);
        assert_int_equal(encoded[0], flag_values[index]);
    }
    btsig_test_assert_error(btsig_ad_decode_flags((btsig_bytes){extension, sizeof extension}, NULL, &flags), BTSIG_OK);
    assert_true(btsig_ad_flags_test(&flags, 8));
    assert_false(btsig_ad_flags_test(&flags, 16));
    assert_false(btsig_ad_flags_test(NULL, 0));
    assert_int_equal(BTSIG_AD_FLAGS_PREVIOUSLY_USED, 0x10);
    btsig_test_assert_error(btsig_ad_decode_flags((btsig_bytes){trailing_zero, sizeof trailing_zero}, NULL, &flags),
                            BTSIG_OK);
    btsig_test_assert_error(btsig_ad_encode_flags(BTSIG_OK, &flags, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, 1);
    assert_int_equal(encoded[0], 0x02);

    btsig_test_assert_error(
        btsig_ad_decode_complete_local_name((btsig_bytes){local_names[0], local_name_sizes[0]}, NULL, &complete),
        BTSIG_OK);
    assert_int_equal(complete.complete_local_name.size, local_name_sizes[0]);
    btsig_test_assert_error(btsig_ad_encode_complete_local_name(BTSIG_OK, &complete, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, local_name_sizes[0]);
    assert_memory_equal(encoded, local_names[0], local_name_sizes[0]);

    btsig_test_assert_error(
        btsig_ad_decode_shortened_local_name((btsig_bytes){local_names[1], local_name_sizes[1]}, NULL, &shortened),
        BTSIG_OK);
    assert_int_equal(shortened.shortened_local_name.size, local_name_sizes[1]);
    memset(encoded, 0xA5, sizeof encoded);
    btsig_complete_local_name saved_complete = complete;
    btsig_test_assert_error(
        btsig_ad_decode_complete_local_name((btsig_bytes){invalid_utf8, sizeof invalid_utf8}, NULL, &complete),
        BTSIG_OUT_OF_RANGE);
    assert_memory_equal(&complete, &saved_complete, sizeof saved_complete);
    shortened.shortened_local_name.size = 1;
    shortened.shortened_local_name.data[0] = 0xC3;
    written = 99;
    btsig_test_assert_error(
        btsig_ad_encode_shortened_local_name(BTSIG_OK, &shortened, encoded, sizeof encoded, &written),
        BTSIG_OUT_OF_RANGE);
    assert_int_equal(written, 99);
    assert_true(encoded[0] == 0xA5);
}

static void test_assigned_number_names_are_exact_and_alias_aware(void** state) {
    const btsig_uuid uuid16 = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = 0x180D}};
    const btsig_uuid uuid32 = {.kind = BTSIG_UUID_KIND_32, .as = {.u32 = 0x180D}};
    btsig_uuid uuid128 = {.kind = BTSIG_UUID_KIND_128};
    btsig_uuid uuid_non_alias = {.kind = BTSIG_UUID_KIND_128, {0}};
    const btsig_uuid unknown = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = 0xFFFF}};
    (void)state;

    btsig_uuid_expand(&uuid16, uuid128.as.u128);
    assert_string_equal(btsig_company_name(0x0000), "Ericsson AB");
    assert_null(btsig_company_name(0xFFFF));
    assert_string_equal(btsig_service_uuid_name(&uuid16), "Heart Rate");
    assert_string_equal(btsig_service_uuid_name(&uuid32), "Heart Rate");
    assert_string_equal(btsig_service_uuid_name(&uuid128), "Heart Rate");
    assert_string_equal(btsig_appearance_name(0x0083), "Laptop");
    assert_null(btsig_appearance_name(0xFFFF));
    assert_null(btsig_service_uuid_name(&unknown));
    assert_null(btsig_service_uuid_name(NULL));
    assert_null(btsig_service_uuid_name(&uuid_non_alias));
}

static void test_aggregate_parser_preserves_fatal_outputs_and_continues_entry_errors(void** state) {
    static const uint8_t payload[] = {
        0x02, 0x0A, 0xFC, 0x02, 0x7F, 0x99, 0x02, 0x09, 0xC3, 0x00,
    };
    static const uint8_t truncated[] = {0x02, 0x0A};
    typedef union parser_scratch {
        max_align_t alignment;
        uint8_t bytes[512];
    } parser_scratch;
    btsig_ad_decoded_entry entries[3] = {0};
    parser_scratch scratch = {.bytes = {0}};
    parser_scratch saved_scratch;
    btsig_ad_decoded_entry saved_entries[3];
    size_t count = 0;
    (void)state;

    btsig_test_assert_error(btsig_ad_parse_payload((btsig_bytes){payload, sizeof payload}, NULL, entries, 3,
                                                   scratch.bytes, sizeof scratch.bytes, &count),
                            BTSIG_OK);
    assert_int_equal(count, 3);
    assert_int_equal(entries[0].type, 0x0A);
    assert_int_equal(entries[0].error.status, BTSIG_OK);
    assert_non_null(entries[0].descriptor);
    assert_int_equal(((const btsig_tx_power_level*)entries[0].value)->tx_power_level, -4);
    assert_int_equal(entries[1].type, 0x7F);
    assert_int_equal(entries[1].error.status, BTSIG_UNKNOWN_AD_TYPE);
    assert_null(entries[1].descriptor);
    assert_null(entries[1].value);
    assert_int_equal(entries[2].type, 0x09);
    assert_int_equal(entries[2].error.status, BTSIG_OUT_OF_RANGE);
    assert_non_null(entries[2].value);
    assert_true(((uintptr_t)entries[2].value % _Alignof(max_align_t)) == 0);
    for (size_t index = 0; index < entries[2].value_size; ++index) {
        assert_int_equal(((const uint8_t*)entries[2].value)[index], 0);
    }

    memset(entries, 0xA5, sizeof entries);
    memset(scratch.bytes, 0x5A, sizeof scratch.bytes);
    memcpy(saved_entries, entries, sizeof entries);
    memcpy(saved_scratch.bytes, scratch.bytes, sizeof scratch.bytes);
    count = 77;
    btsig_test_assert_error(btsig_ad_parse_payload((btsig_bytes){truncated, sizeof truncated}, NULL, entries, 3,
                                                   scratch.bytes, sizeof scratch.bytes, &count),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(count, 77);
    assert_memory_equal(entries, saved_entries, sizeof entries);
    assert_memory_equal(scratch.bytes, saved_scratch.bytes, sizeof scratch.bytes);

    btsig_test_assert_error(btsig_ad_parse_payload((btsig_bytes){payload, sizeof payload}, NULL, entries, 2,
                                                   scratch.bytes, sizeof scratch.bytes, &count),
                            BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(count, 77);
    assert_memory_equal(entries, saved_entries, sizeof entries);
    assert_memory_equal(scratch.bytes, saved_scratch.bytes, sizeof scratch.bytes);

    btsig_test_assert_error(
        btsig_ad_parse_payload((btsig_bytes){payload, sizeof payload}, NULL, entries, 3, scratch.bytes, 1, &count),
        BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(count, 77);
    assert_memory_equal(entries, saved_entries, sizeof entries);
    assert_memory_equal(scratch.bytes, saved_scratch.bytes, sizeof scratch.bytes);
}

static void test_advertising_builder_is_transactional_and_round_trips(void** state) {
    btsig_ad_builder builder = {0};
    btsig_tx_power_level power = {.tx_power_level = -4};
    uint8_t output[8] = {0xA5, 0xA5, 0xA5, 0xA5, 0xA5, 0xA5, 0xA5, 0xA5};
    const uint8_t expected[] = {0x02, 0x0A, 0xFC, 0x02, 0x7F, 0x99, 0x00};
    const uint8_t original_short[] = {0xAA, 0xBB};
    const uint8_t raw[] = {0x99};
    size_t written = 0;
    btsig_ad_decoded_entry entries[2] = {0};
    uint8_t scratch[32] = {0};
    size_t count = 0;
    (void)state;

    btsig_test_assert_error(btsig_ad_builder_init(output, sizeof output, &builder), BTSIG_OK);
    btsig_test_assert_error(btsig_ad_builder_append_typed(&builder, BTSIG_AD_TYPE_TX_POWER_LEVEL, &power, sizeof power),
                            BTSIG_OK);
    btsig_test_assert_error(
        btsig_ad_builder_append_raw(&builder,
                                    (btsig_ad_structure){.type = 0x7F, .data = {.data = raw, .size = sizeof raw}}),
        BTSIG_OK);
    btsig_test_assert_error(btsig_ad_builder_finish(&builder, true, &written), BTSIG_OK);
    assert_int_equal(written, sizeof expected);
    assert_memory_equal(output, expected, sizeof expected);
    btsig_test_assert_error(
        btsig_ad_parse_payload((btsig_bytes){output, written}, NULL, entries, 2, scratch, sizeof scratch, &count),
        BTSIG_OK);
    assert_int_equal(count, 2);
    assert_int_equal(entries[0].error.status, BTSIG_OK);
    assert_int_equal(entries[1].error.status, BTSIG_UNKNOWN_AD_TYPE);

    uint8_t short_output[2] = {0xAA, 0xBB};
    btsig_ad_builder short_builder = {0};
    btsig_test_assert_error(btsig_ad_builder_init(short_output, sizeof short_output, &short_builder), BTSIG_OK);
    btsig_test_assert_error(
        btsig_ad_builder_append_typed(&short_builder, BTSIG_AD_TYPE_TX_POWER_LEVEL, &power, sizeof power),
        BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(short_builder.offset, 0);
    assert_memory_equal(short_output, original_short, sizeof short_output);

    uint8_t maximum_data[255] = {0};
    uint8_t maximum_output[256] = {0};
    btsig_ad_builder maximum = {0};
    btsig_test_assert_error(btsig_ad_builder_init(maximum_output, sizeof maximum_output, &maximum), BTSIG_OK);
    btsig_test_assert_error(
        btsig_ad_builder_append_raw(&maximum,
                                    (btsig_ad_structure){.type = 0x7E, .data = {.data = maximum_data, .size = 254}}),
        BTSIG_OK);
    assert_int_equal(maximum.offset, 256);
    btsig_test_assert_error(
        btsig_ad_builder_append_raw(&maximum,
                                    (btsig_ad_structure){.type = 0x7E, .data = {.data = maximum_data, .size = 255}}),
        BTSIG_OUT_OF_RANGE);
    assert_int_equal(maximum.offset, 256);

    written = 123;
    btsig_ad_builder exact = {short_output, sizeof short_output, 2};
    btsig_test_assert_error(btsig_ad_builder_finish(&exact, true, &written), BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(written, 123);
    assert_memory_equal(short_output, original_short, sizeof short_output);
}

static void test_advertising_uuid_lists_and_service_data_round_trip(void** state) {
    const uint8_t list16_wire[] = {0x0D, 0x18, 0x0E, 0x18};
    const uint8_t list32_wire[] = {0x78, 0x56, 0x34, 0x12};
    const uint8_t list128_wire[] = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                    0x00, 0x10, 0x00, 0x00, 0x0D, 0x18, 0x00, 0x00};
    const uint8_t service16_wire[] = {0x0D, 0x18, 0xAA, 0xBB};
    const uint8_t service32_wire[] = {0x78, 0x56, 0x34, 0x12};
    const uint8_t malformed_list16[] = {0x0D, 0x18, 0x0E};
    btsig_complete_list_of_16_bit_service_or_service_class_uuids list16 = {0};
    btsig_complete_list_of_32_bit_service_or_service_class_uuids list32 = {0};
    btsig_complete_list_of_128_bit_service_or_service_class_uuids list128 = {0};
    btsig_service_data_16_bit_uuid service16 = {0};
    btsig_service_data_32_bit_uuid service32 = {0};
    btsig_service_data_128_bit_uuid service128 = {0};
    uint8_t encoded[sizeof list16_wire] = {0};
    uint8_t encoded32[sizeof list32_wire] = {0};
    uint8_t encoded128[sizeof list128_wire] = {0};
    uint8_t maximum_list16_wire[254] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_ad_decode_complete_list_of_16_bit_service_or_service_class_uuids(
                                (btsig_bytes){list16_wire, sizeof list16_wire}, NULL, &list16),
                            BTSIG_OK);
    assert_int_equal(list16.service_or_service_class_uuids.count, 2);
    assert_int_equal(list16.service_or_service_class_uuids.data[0], 0x180D);
    assert_int_equal(list16.service_or_service_class_uuids.data[1], 0x180E);
    btsig_test_assert_error(btsig_ad_encode_complete_list_of_16_bit_service_or_service_class_uuids(
                                BTSIG_OK, &list16, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, list16_wire, sizeof list16_wire);

    btsig_test_assert_error(btsig_ad_decode_complete_list_of_32_bit_service_or_service_class_uuids(
                                (btsig_bytes){list32_wire, sizeof list32_wire}, NULL, &list32),
                            BTSIG_OK);
    assert_int_equal(list32.service_or_service_class_uuids.data[0], 0x12345678);
    btsig_test_assert_error(btsig_ad_encode_complete_list_of_32_bit_service_or_service_class_uuids(
                                BTSIG_OK, &list32, encoded32, sizeof encoded32, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded32, list32_wire, sizeof list32_wire);
    btsig_test_assert_error(btsig_ad_decode_complete_list_of_128_bit_service_or_service_class_uuids(
                                (btsig_bytes){list128_wire, sizeof list128_wire}, NULL, &list128),
                            BTSIG_OK);
    assert_memory_equal(list128.service_or_service_class_uuids.data[0], list128_wire, sizeof list128_wire);
    btsig_test_assert_error(btsig_ad_encode_complete_list_of_128_bit_service_or_service_class_uuids(
                                BTSIG_OK, &list128, encoded128, sizeof encoded128, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded128, list128_wire, sizeof list128_wire);

    btsig_test_assert_error(btsig_ad_decode_service_data_16_bit_uuid(
                                (btsig_bytes){service16_wire, sizeof service16_wire}, NULL, &service16),
                            BTSIG_OK);
    assert_int_equal(service16.service_uuid, 0x180D);
    assert_int_equal(service16.additional_service_data.count, 2);
    assert_memory_equal(service16.additional_service_data.data, service16_wire + 2, 2);
    btsig_test_assert_error(
        btsig_ad_encode_service_data_16_bit_uuid(BTSIG_OK, &service16, encoded, sizeof service16_wire, &written),
        BTSIG_OK);
    assert_memory_equal(encoded, service16_wire, sizeof service16_wire);
    btsig_test_assert_error(btsig_ad_decode_service_data_32_bit_uuid(
                                (btsig_bytes){service32_wire, sizeof service32_wire}, NULL, &service32),
                            BTSIG_OK);
    assert_int_equal(service32.service_uuid, 0x12345678);
    assert_int_equal(service32.additional_service_data.count, 0);
    btsig_test_assert_error(
        btsig_ad_encode_service_data_32_bit_uuid(BTSIG_OK, &service32, encoded32, sizeof service32_wire, &written),
        BTSIG_OK);
    assert_memory_equal(encoded32, service32_wire, sizeof service32_wire);
    btsig_test_assert_error(
        btsig_ad_decode_service_data_128_bit_uuid((btsig_bytes){list128_wire, sizeof list128_wire}, NULL, &service128),
        BTSIG_OK);
    assert_memory_equal(service128.service_uuid, list128_wire, BTSIG_UUID128_OCTETS);
    assert_int_equal(service128.additional_service_data.count, 0);
    btsig_test_assert_error(
        btsig_ad_encode_service_data_128_bit_uuid(BTSIG_OK, &service128, encoded128, sizeof encoded128, &written),
        BTSIG_OK);
    assert_memory_equal(encoded128, list128_wire, sizeof list128_wire);

    list16.service_or_service_class_uuids.count = 127;
    btsig_test_assert_error(btsig_ad_encode_complete_list_of_16_bit_service_or_service_class_uuids(
                                BTSIG_OK, &list16, maximum_list16_wire, sizeof maximum_list16_wire, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof maximum_list16_wire);
    list16.service_or_service_class_uuids.count = 128;
    btsig_test_assert_error(btsig_ad_encode_complete_list_of_16_bit_service_or_service_class_uuids(
                                BTSIG_OK, &list16, maximum_list16_wire, sizeof maximum_list16_wire, &written),
                            BTSIG_LENGTH_MISMATCH);

    list16.service_or_service_class_uuids.count = 2;
    btsig_test_assert_error(btsig_ad_decode_complete_list_of_16_bit_service_or_service_class_uuids(
                                (btsig_bytes){malformed_list16, sizeof malformed_list16}, NULL, &list16),
                            BTSIG_LENGTH_MISMATCH);
    written = 19;
    btsig_test_assert_error(btsig_ad_encode_complete_list_of_16_bit_service_or_service_class_uuids(
                                BTSIG_OK, &list16, encoded, sizeof list16_wire - 1, &written),
                            BTSIG_BUFFER_TOO_SMALL);
    assert_int_equal(written, 19);
}

static void test_advertising_remainder_respects_ltv_limit(void** state) {
    uint8_t maximum[254] = {0};
    uint8_t too_long[255] = {0};
    btsig_manufacturer_specific_data value = {0};
    (void)state;

    btsig_test_assert_error(
        btsig_ad_decode_payload(0xFF, (btsig_bytes){maximum, sizeof maximum}, NULL, &value, sizeof value), BTSIG_OK);
    assert_int_equal(value.manufacturer_specific_data.count, 252);
    btsig_test_assert_error(
        btsig_ad_decode_payload(0xFF, (btsig_bytes){too_long, sizeof too_long}, NULL, &value, sizeof value),
        BTSIG_LENGTH_MISMATCH);
}

static void test_known_characteristic_round_trip(void** state) {
    const uint8_t wire[] = {73};
    btsig_battery_level value = {0};
    uint8_t output[1] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.battery_level, 73);
    btsig_test_assert_error(btsig_encode_battery_level(BTSIG_OK, &value, output, sizeof output, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(output, wire, sizeof wire);
}

static void test_generated_enum_avoids_public_status_tag(void** state) {
    const uint8_t wire[] = {0x01, 0x00, 0x34, 0x12, 0x01, 0x00, 0x00};
    btsig_imd_status value = {
        .status = BTSIG_IMD_STATUS_STATUS_USER_DEFINED_LOW_RED_LIMIT_OF_THE_PROCESS_TOLERANCE_VALUE_EXCEEDED,
    };
    uint8_t output[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_imd_status((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.status,
                     BTSIG_IMD_STATUS_STATUS_USER_DEFINED_LOW_RED_LIMIT_OF_THE_PROCESS_TOLERANCE_VALUE_EXCEEDED);
    assert_int_equal(value.status_reserved, 0);
    assert_int_equal(value.uuid, 0x1234);
    btsig_test_assert_error(btsig_encode_imd_status(BTSIG_OK, &value, output, sizeof output, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(output, wire, sizeof wire);
}

static void test_optional_scaled_variable_and_uuid_workflows(void** state) {
    const uint8_t measurement_wire[] = {0x03, 0x00, 0x01, 0x50, 0x64, 0x00, 0x0A, 0x00, 0x00, 0x00};
    const uint8_t uuid_wire[] = {0x0D, 0x18};
    const uint8_t text_wire[] = {0xC3, 0xA9, 'x', 0};
    btsig_rsc_measurement measurement = {
        .flags = BTSIG_RSC_MEASUREMENT_FLAGS_INSTANTANEOUS_STRIDE_LENGTH_PRESENT,
    };
    btsig_object_type object = {0};
    btsig_media_player_name name = {0};
    btsig_report_map map = {0};
    uint8_t output[sizeof measurement_wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(
        btsig_decode_rsc_measurement((btsig_bytes){measurement_wire, sizeof measurement_wire}, NULL, &measurement),
        BTSIG_OK);
    assert_float_equal(measurement.instantaneous_speed, 1.0, 1e-12);
    assert_float_equal(measurement.instantaneous_stride_length, 1.0, 1e-12);
    assert_float_equal(measurement.total_distance, 1.0, 1e-12);
    btsig_test_assert_error(btsig_encode_rsc_measurement(BTSIG_OK, &measurement, output, sizeof output, &written),
                            BTSIG_OK);
    assert_memory_equal(output, measurement_wire, sizeof measurement_wire);

    btsig_test_assert_error(btsig_decode_object_type((btsig_bytes){uuid_wire, sizeof uuid_wire}, NULL, &object),
                            BTSIG_OK);
    assert_int_equal(object.object_type.kind, BTSIG_UUID_KIND_16);
    assert_int_equal(object.object_type.as.u16, 0x180D);
    btsig_test_assert_error(btsig_decode_media_player_name((btsig_bytes){text_wire, sizeof text_wire}, NULL, &name),
                            BTSIG_OK);
    assert_memory_equal(name.media_player_name.data, text_wire, sizeof text_wire);
    btsig_test_assert_error(btsig_decode_report_map((btsig_bytes){text_wire, sizeof text_wire}, NULL, &map), BTSIG_OK);
    assert_int_equal(map.report_map.count, sizeof text_wire);
    assert_memory_equal(map.report_map.data, text_wire, sizeof text_wire);
}

static void test_public_uuid32_kind(void** state) {
    // 12345678-0000-1000-8000-00805F9B34FB, least significant octet first.
    const uint8_t expanded[BTSIG_UUID128_OCTETS] = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                                    0x00, 0x10, 0x00, 0x00, 0x78, 0x56, 0x34, 0x12};
    const uint8_t wire[BTSIG_UUID32_OCTETS] = {0x78, 0x56, 0x34, 0x12};
    btsig_uuid uuid32 = {.kind = BTSIG_UUID_KIND_32};
    const btsig_uuid low16 = {.kind = BTSIG_UUID_KIND_16, .as.u16 = 0x5678};
    btsig_uuid alias128 = {.kind = BTSIG_UUID_KIND_128};
    btsig_uuid128 out = {0};
    uint8_t written[BTSIG_UUID32_OCTETS] = {0};
    (void)state;

    uuid32.as.u32 = btsig_uuid32_read(wire);
    assert_int_equal(uuid32.kind, BTSIG_UUID_KIND_32);
    assert_int_equal(uuid32.as.u32, 0x12345678);
    btsig_uuid32_write(uuid32.as.u32, written);
    assert_memory_equal(written, wire, sizeof wire);
    btsig_uuid_expand(&uuid32, out);
    assert_memory_equal(out, expanded, sizeof expanded);
    memcpy(alias128.as.u128, expanded, sizeof expanded);
    assert_true(btsig_uuid_equal(&uuid32, &alias128));
    assert_false(btsig_uuid128_on_base(expanded));
    assert_false(btsig_uuid_equal(&uuid32, &low16));
}

static void test_all_failure_categories_preserve_outputs(void** state) {
    const uint8_t two_bytes[] = {1, 2};
    const uint8_t unknown_power[] = {0xFF, 0xFF, 0xFF};
    const uint8_t invalid_power[] = {0xFE, 0xFF, 0xFF};
    btsig_battery_level battery = {.battery_level = 7};
    btsig_battery_level preserved = {.battery_level = 7};
    btsig_power power = {0};
    uint8_t output[] = {0xAA};
    size_t written = 19;
    (void)state;

    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){NULL, 0}, NULL, &battery),
                            BTSIG_INSUFFICIENT_DATA);
    assert_int_equal(battery.battery_level, preserved.battery_level);
    btsig_test_assert_error(btsig_decode_battery_level((btsig_bytes){two_bytes, sizeof two_bytes}, NULL, &battery),
                            BTSIG_LENGTH_MISMATCH);
    assert_int_equal(battery.battery_level, preserved.battery_level);

    battery.battery_level = 101;
    btsig_test_assert_error(btsig_encode_battery_level(BTSIG_OK, &battery, output, sizeof output, &written),
                            BTSIG_OUT_OF_RANGE);
    assert_int_equal(written, 19);
    assert_int_equal(output[0], 0xAA);
    battery.battery_level = 100;
    btsig_test_assert_error(btsig_encode_battery_level(BTSIG_OK, &battery, NULL, 0, &written), BTSIG_BUFFER_TOO_SMALL);
    btsig_test_assert_error(btsig_encode_battery_level(BTSIG_OK, NULL, output, sizeof output, &written),
                            BTSIG_INVALID_ARGUMENT);

    btsig_test_assert_error(btsig_decode_power((btsig_bytes){unknown_power, sizeof unknown_power}, NULL, &power),
                            BTSIG_NOT_KNOWN);
    btsig_test_assert_error(btsig_decode_power((btsig_bytes){invalid_power, sizeof invalid_power}, NULL, &power),
                            BTSIG_NOT_VALID);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_public_headers_compile_with_public_status),
        cmocka_unit_test(test_advertising_iterator_and_typed_decode),
        cmocka_unit_test(test_advertising_errors_are_explicit),
        cmocka_unit_test(test_advertising_flags_and_local_name_round_trip),
        cmocka_unit_test(test_assigned_number_names_are_exact_and_alias_aware),
        cmocka_unit_test(test_aggregate_parser_preserves_fatal_outputs_and_continues_entry_errors),
        cmocka_unit_test(test_advertising_builder_is_transactional_and_round_trips),
        cmocka_unit_test(test_advertising_uuid_lists_and_service_data_round_trip),
        cmocka_unit_test(test_advertising_remainder_respects_ltv_limit),
        cmocka_unit_test(test_known_characteristic_round_trip),
        cmocka_unit_test(test_generated_enum_avoids_public_status_tag),
        cmocka_unit_test(test_optional_scaled_variable_and_uuid_workflows),
        cmocka_unit_test(test_public_uuid32_kind),
        cmocka_unit_test(test_all_failure_categories_preserve_outputs),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
#include "btsig/ad/flags.h"
