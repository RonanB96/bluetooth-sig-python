#include "btsig/br_edr_handover_data.h"
#include "btsig/esl_address.h"
#include "btsig/esl_current_absolute_time.h"

#include <string.h>

#include "test_support.h"

static void test_esl_current_absolute_time_accepts_one(void** state) {
    const uint8_t wire[] = {0x01, 0x00, 0x00, 0x00};
    btsig_esl_current_absolute_time value = {.esl_current_absolute_time = 1};
    uint8_t encoded[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_esl_current_absolute_time((btsig_bytes){wire, sizeof wire}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.esl_current_absolute_time, 1);
    value.esl_current_absolute_time = 1;
    btsig_test_assert_error(btsig_encode_esl_current_absolute_time(&value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_int_equal(written, sizeof wire);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_br_edr_features_ignore_rfu_on_receive_and_reject_on_send(void** state) {
    const uint8_t rfu[] = {0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
    const uint8_t zero[] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
    btsig_br_edr_handover_data value = {.br_edr_features = 1};
    uint8_t encoded[sizeof zero] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_br_edr_handover_data((btsig_bytes){rfu, sizeof rfu}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.br_edr_features, 1);
    value.br_edr_features = 1;
    btsig_test_assert_error(btsig_encode_br_edr_handover_data(&value, encoded, sizeof encoded, &written),
                            BTSIG_OUT_OF_RANGE);
    value.br_edr_features = 0;
    btsig_test_assert_error(btsig_encode_br_edr_handover_data(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof zero);
    assert_memory_equal(encoded, zero, sizeof zero);
}

static void test_esl_address_packed_rfu_rejects_set_bit_on_both_paths(void** state) {
    const uint8_t rfu[] = {0x42, 0x80};
    btsig_esl_address value = {.esl_id = 0x42, .group_id = 0, .rfu = 1};
    uint8_t encoded[sizeof rfu] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_esl_address((btsig_bytes){rfu, sizeof rfu}, NULL, &value), BTSIG_OUT_OF_RANGE);
    btsig_test_assert_error(btsig_encode_esl_address(&value, encoded, sizeof encoded, &written), BTSIG_OUT_OF_RANGE);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_esl_current_absolute_time_accepts_one),
        cmocka_unit_test(test_br_edr_features_ignore_rfu_on_receive_and_reject_on_send),
        cmocka_unit_test(test_esl_address_packed_rfu_rejects_set_bit_on_both_paths),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
