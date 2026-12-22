#include "btsig/ad/broadcast_name.h"
#include "btsig/ad/channel_map_update_indication.h"
#include "btsig/ad/le_supported_features.h"
#include "btsig/ad/n3d_information_data.h"
#include "btsig/ad/public_target_address.h"
#include "btsig/ad/random_target_address.h"
#include "btsig/ad/resolvable_set_identifier.h"
#include "btsig/ad/uri.h"
#include "btsig/service_data/blood_pressure_service_data.h"
#include "btsig/service_data/common_audio_service_data.h"
#include "btsig/service_data/service_data.h"
#include "btsig/service_data/weight_scale_service_data.h"

#include "test_support.h"

static btsig_uuid uuid16(uint16_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = value}};
    return uuid;
}

static void test_target_address_uri_and_features_round_trip(void** state) {
    const uint8_t public_wire[] = {0x01, 0x02, 0x03, 0x04, 0x05, 0x06};
    const uint8_t uri_wire[] = {0x16, 'e', 'x', 'a', 'm', 'p', 'l', 'e', '.', 'o', 'r', 'g'};
    const uint8_t features_wire[] = {0x01, 0x02};
    btsig_public_target_address public_address = {0};
    btsig_random_target_address random_address = {0};
    btsig_uri uri = {0};
    btsig_le_supported_features features = {0};
    uint8_t encoded[16] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(
        btsig_ad_decode_public_target_address((btsig_bytes){public_wire, sizeof public_wire}, NULL, &public_address),
        BTSIG_OK);
    assert_int_equal(public_address.public_target_address.count, 1);
    assert_int_equal(public_address.public_target_address.data[0], 0x060504030201ULL);
    btsig_test_assert_error(btsig_ad_encode_public_target_address(&public_address, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, public_wire, sizeof public_wire);

    btsig_test_assert_error(
        btsig_ad_decode_random_target_address((btsig_bytes){public_wire, sizeof public_wire}, NULL, &random_address),
        BTSIG_OK);
    assert_int_equal(random_address.random_target_address.data[0], 0x060504030201ULL);

    btsig_test_assert_error(btsig_ad_decode_uri((btsig_bytes){uri_wire, sizeof uri_wire}, NULL, &uri), BTSIG_OK);
    assert_int_equal(uri.uri.size, sizeof uri_wire);
    btsig_test_assert_error(btsig_ad_encode_uri(&uri, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, uri_wire, sizeof uri_wire);

    btsig_test_assert_error(
        btsig_ad_decode_le_supported_features((btsig_bytes){features_wire, sizeof features_wire}, NULL, &features),
        BTSIG_OK);
    assert_int_equal(features.le_supported_features.count, 2);
    assert_int_equal(features.le_supported_features.data[1], 0x02);
}

static void test_channel_map_rsi_and_broadcast_name_round_trip(void** state) {
    const uint8_t channel_wire[] = {0xFF, 0xFF, 0xFF, 0xFF, 0x1F, 0x34, 0x12};
    const uint8_t rsi_wire[] = {0x11, 0x22, 0x33, 0x44, 0x55, 0x66};
    const uint8_t name_wire[] = {'G', 'a', 't', 'e', ' ', '3'};
    btsig_channel_map_update_indication channel = {0};
    btsig_resolvable_set_identifier rsi = {0};
    btsig_broadcast_name name = {0};
    uint8_t encoded[8] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(
        btsig_ad_decode_channel_map_update_indication((btsig_bytes){channel_wire, sizeof channel_wire}, NULL, &channel),
        BTSIG_OK);
    assert_int_equal(channel.chm.count, 5);
    assert_int_equal(channel.instant, 0x1234);
    btsig_test_assert_error(btsig_ad_encode_channel_map_update_indication(&channel, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, channel_wire, sizeof channel_wire);

    btsig_test_assert_error(
        btsig_ad_decode_resolvable_set_identifier((btsig_bytes){rsi_wire, sizeof rsi_wire}, NULL, &rsi), BTSIG_OK);
    assert_int_equal(rsi.resolvable_set_identifier, 0x665544332211ULL);

    btsig_test_assert_error(btsig_ad_decode_broadcast_name((btsig_bytes){name_wire, sizeof name_wire}, NULL, &name),
                            BTSIG_OK);
    assert_int_equal(name.broadcast_name.size, sizeof name_wire);
}

static void test_typed_service_data_remainders_from_recorded_grammar(void** state) {
    const uint8_t weight_wire[] = {0x01, 0x02};
    const uint8_t audio_wire[] = {0x01};
    const btsig_uuid weight = uuid16(0x181D);
    const btsig_uuid pressure = uuid16(0x1810);
    const btsig_uuid audio = uuid16(0x1853);
    btsig_weight_scale_service_data weight_value = {0};
    btsig_blood_pressure_service_data pressure_value = {0};
    btsig_common_audio_service_data audio_value = {0};
    (void)state;

    btsig_test_assert_error(btsig_decode_service_data_remainder(&weight, (btsig_bytes){weight_wire, sizeof weight_wire},
                                                                NULL, &weight_value, sizeof weight_value),
                            BTSIG_OK);
    assert_int_equal(weight_value.user_id_list.count, 2);
    assert_int_equal(weight_value.user_id_list.data[1], 0x02);
    btsig_test_assert_error(btsig_decode_service_data_remainder(&pressure,
                                                                (btsig_bytes){weight_wire, sizeof weight_wire}, NULL,
                                                                &pressure_value, sizeof pressure_value),
                            BTSIG_OK);
    assert_int_equal(pressure_value.user_id_list.count, 2);
    btsig_test_assert_error(btsig_decode_service_data_remainder(&audio, (btsig_bytes){audio_wire, sizeof audio_wire},
                                                                NULL, &audio_value, sizeof audio_value),
                            BTSIG_OK);
    assert_int_equal(audio_value.announcement_type, 0x01);
}

static void test_3d_information_keeps_reserved_bits_and_remainder(void** state) {
    const uint8_t wire[] = {0x8F, 0x50, 0x11};
    btsig_n3d_information_data value = {0};
    uint8_t encoded[4] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_ad_decode_n3d_information_data((btsig_bytes){wire, sizeof wire}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.information_flags, 0x87);
    assert_int_equal(value.information_flags_reserved, 0x01);
    assert_int_equal(value.path_loss_threshold, 0x50);
    assert_int_equal(value.additional_3d_information.count, 1);
    assert_int_equal(value.additional_3d_information.data[0], 0x11);
    btsig_test_assert_error(btsig_ad_encode_n3d_information_data(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, wire, sizeof wire);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_target_address_uri_and_features_round_trip),
        cmocka_unit_test(test_channel_map_rsi_and_broadcast_name_round_trip),
        cmocka_unit_test(test_typed_service_data_remainders_from_recorded_grammar),
        cmocka_unit_test(test_3d_information_keeps_reserved_bits_and_remainder),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
