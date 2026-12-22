#include "btsig/ad/service_data_16_bit_uuid.h"
#include "btsig/service_data/environmental_sensing_service_data.h"
#include "btsig/service_data/service_data.h"
#include "btsig/types/uuid.h"

#include "test_support.h"

enum {
    environmental_sensing_uuid = 0x181A,
    heart_rate_uuid = 0x180D,
    change_index = 0x1234,
};

static btsig_uuid uuid16(uint16_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = value}};
    return uuid;
}

static btsig_uuid uuid32(uint32_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_32, .as = {.u32 = value}};
    return uuid;
}

static void test_ess_payload_round_trip_uses_uuid_and_two_octet_change_index(void** state) {
    const uint8_t wire[] = {0x1A, 0x18, 0x34, 0x12};
    const uint8_t remainder_wire[] = {0x34, 0x12};
    const btsig_uuid ess = uuid16(environmental_sensing_uuid);
    const btsig_schema_descriptor* descriptor = NULL;
    btsig_environmental_sensing_service_data remainder = {0};
    btsig_environmental_sensing_service_data_payload payload = {0};
    uint8_t encoded[sizeof wire] = {0};
    uint8_t encoded_remainder[sizeof remainder_wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_service_data_remainder_descriptor(&ess, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, environmental_sensing_uuid);
    btsig_test_assert_error(
        btsig_decode_service_data_remainder(&ess, (btsig_bytes){wire + 2, 2}, NULL, &remainder, sizeof remainder),
        BTSIG_OK);
    assert_int_equal(remainder.change_index, change_index);
    btsig_test_assert_error(btsig_encode_service_data_remainder(&ess, &remainder, sizeof remainder, encoded_remainder,
                                                                sizeof encoded_remainder, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof remainder_wire);
    assert_memory_equal(encoded_remainder, remainder_wire, sizeof remainder_wire);
    btsig_test_assert_error(
        btsig_decode_environmental_sensing_service_data_payload((btsig_bytes){wire, sizeof wire}, NULL, &payload),
        BTSIG_OK);
    assert_int_equal(payload.service_uuid, environmental_sensing_uuid);
    assert_int_equal(payload.remainder.change_index, change_index);
    btsig_test_assert_error(
        btsig_encode_environmental_sensing_service_data_payload(&payload, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_ess_lookup_accepts_32_bit_and_sig_base_128_bit_uuids(void** state) {
    const uint8_t remainder_wire[] = {0x34, 0x12};
    const btsig_uuid ess16 = uuid16(environmental_sensing_uuid);
    const btsig_uuid ess32 = uuid32(environmental_sensing_uuid);
    btsig_uuid ess128 = {.kind = BTSIG_UUID_KIND_128};
    const btsig_schema_descriptor* descriptor = NULL;
    btsig_environmental_sensing_service_data remainder = {0};
    uint8_t encoded[sizeof remainder_wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_uuid_expand(&ess16, ess128.as.u128);
    btsig_test_assert_error(btsig_service_data_remainder_descriptor(&ess32, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, environmental_sensing_uuid);
    btsig_test_assert_error(btsig_service_data_remainder_descriptor(&ess128, &descriptor), BTSIG_OK);
    assert_int_equal(descriptor->identity.uuid, environmental_sensing_uuid);
    btsig_test_assert_error(btsig_decode_service_data_remainder(&ess128,
                                                                (btsig_bytes){remainder_wire, sizeof remainder_wire},
                                                                NULL, &remainder, descriptor->layout.size),
                            BTSIG_OK);
    assert_int_equal(remainder.change_index, change_index);
    btsig_test_assert_error(btsig_encode_service_data_remainder(&ess32, &remainder, descriptor->layout.size, encoded,
                                                                sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof remainder_wire);
    assert_memory_equal(encoded, remainder_wire, sizeof remainder_wire);
}

static void test_ess_remainder_rejects_any_length_other_than_two(void** state) {
    const uint8_t short_payload[] = {0x1A, 0x18, 0x34};
    const uint8_t long_payload[] = {0x1A, 0x18, 0x34, 0x12, 0x56};
    const uint8_t uuid_only[] = {0x1A, 0x18};
    btsig_environmental_sensing_service_data remainder = {0};
    btsig_environmental_sensing_service_data_payload payload = {0};
    const btsig_uuid ess = uuid16(environmental_sensing_uuid);
    (void)state;

    btsig_test_assert_error(btsig_decode_service_data_remainder(&ess, (btsig_bytes){short_payload + 2, 1}, NULL,
                                                                &remainder, sizeof remainder),
                            BTSIG_INSUFFICIENT_DATA);
    btsig_test_assert_error(btsig_decode_service_data_remainder(&ess, (btsig_bytes){long_payload + 2, 3}, NULL,
                                                                &remainder, sizeof remainder),
                            BTSIG_LENGTH_MISMATCH);
    btsig_test_assert_error(btsig_decode_environmental_sensing_service_data_payload(
                                (btsig_bytes){short_payload, sizeof short_payload}, NULL, &payload),
                            BTSIG_INSUFFICIENT_DATA);
    btsig_test_assert_error(btsig_decode_environmental_sensing_service_data_payload(
                                (btsig_bytes){long_payload, sizeof long_payload}, NULL, &payload),
                            BTSIG_LENGTH_MISMATCH);
    btsig_test_assert_error(btsig_decode_environmental_sensing_service_data_payload(
                                (btsig_bytes){uuid_only, sizeof uuid_only}, NULL, &payload),
                            BTSIG_INSUFFICIENT_DATA);
}

static void test_unmapped_service_data_stays_opaque(void** state) {
    const uint8_t wire[] = {0x0D, 0x18, 0xAA, 0xBB};
    const btsig_uuid heart_rate = uuid16(heart_rate_uuid);
    const btsig_schema_descriptor* descriptor = NULL;
    btsig_service_data_16_bit_uuid service = {0};
    (void)state;

    btsig_test_assert_error(btsig_service_data_remainder_descriptor(&heart_rate, &descriptor), BTSIG_UNKNOWN_UUID);
    btsig_test_assert_error(btsig_ad_decode_service_data_16_bit_uuid((btsig_bytes){wire, sizeof wire}, NULL, &service),
                            BTSIG_OK);
    assert_int_equal(service.service_uuid, heart_rate_uuid);
    assert_int_equal(service.additional_service_data.count, 2);
    assert_memory_equal(service.additional_service_data.data, wire + 2, 2);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_ess_payload_round_trip_uses_uuid_and_two_octet_change_index),
        cmocka_unit_test(test_ess_lookup_accepts_32_bit_and_sig_base_128_bit_uuids),
        cmocka_unit_test(test_ess_remainder_rejects_any_length_other_than_two),
        cmocka_unit_test(test_unmapped_service_data_stays_opaque),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
