#include "btsig/presence_contract.h"
#include "btsig/rsc_measurement.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#define NEAR(actual, expected) (fabs((actual) - (expected)) < 1e-9)

// YAML flags: bit 0 stride length present, bit 1 total distance present.
static void check_rsc_measurement(void) {
    const uint8_t both[] = {0x03, 0x00, 0x01, 0x50, 0x64, 0x00, 0x0A, 0x00, 0x00, 0x00};
    btsig_rsc_measurement value;
    memset(&value, 0xA5, sizeof value);
    assert(btsig_decode_rsc_measurement((btsig_bytes){both, sizeof both}, NULL, &value).status == BTSIG_OK);
    assert(NEAR(value.instantaneous_speed, 1.0));
    assert(value.instantaneous_cadence == 0x50);
    assert(NEAR(value.instantaneous_stride_length, 1.0));
    assert(NEAR(value.total_distance, 1.0));
    uint8_t out[sizeof both] = {0};
    size_t written = 0;
    assert(btsig_encode_rsc_measurement(BTSIG_OK, &value, out, sizeof out, &written).status == BTSIG_OK);
    assert(written == sizeof both && memcmp(out, both, sizeof both) == 0);

    const uint8_t distance_only[] = {0x02, 0x00, 0x01, 0x50, 0x0A, 0x00, 0x00, 0x00};
    memset(&value, 0xA5, sizeof value);
    assert(btsig_decode_rsc_measurement((btsig_bytes){distance_only, sizeof distance_only}, NULL, &value).status ==
           BTSIG_OK);
    assert(value.instantaneous_stride_length == 0.0);
    assert(NEAR(value.total_distance, 1.0));

    const uint8_t neither[] = {0x00, 0x00, 0x01, 0x50};
    assert(btsig_decode_rsc_measurement((btsig_bytes){neither, sizeof neither}, NULL, &value).status == BTSIG_OK);
    assert(value.instantaneous_stride_length == 0.0 && value.total_distance == 0.0);
    // The flags word decides what is encoded, not the stale member values.
    value.total_distance = 5.0;
    assert(btsig_encode_rsc_measurement(BTSIG_OK, &value, out, sizeof out, &written).status == BTSIG_OK);
    assert(written == sizeof neither && memcmp(out, neither, sizeof neither) == 0);
}

static void check_rsc_length_errors(void) {
    btsig_rsc_measurement value;
    memset(&value, 0xA5, sizeof value);
    const btsig_rsc_measurement before = value;
    // Flags promise a stride length and a total distance.
    const uint8_t truncated[] = {0x03, 0x00, 0x01, 0x50, 0x64, 0x00, 0x0A};
    assert(btsig_decode_rsc_measurement((btsig_bytes){truncated, sizeof truncated}, NULL, &value).status ==
           BTSIG_INSUFFICIENT_DATA);
    const uint8_t trailing[] = {0x00, 0x00, 0x01, 0x50, 0x00};
    assert(btsig_decode_rsc_measurement((btsig_bytes){trailing, sizeof trailing}, NULL, &value).status ==
           BTSIG_LENGTH_MISMATCH);
    const uint8_t mandatory_short[] = {0x00, 0x00, 0x01};
    assert(btsig_decode_rsc_measurement((btsig_bytes){mandatory_short, sizeof mandatory_short}, NULL, &value).status ==
           BTSIG_INSUFFICIENT_DATA);
    assert(memcmp(&value, &before, sizeof value) == 0);
}

// presence_contract: flags bit 0 selects the 8-bit (clear) or 16-bit (set) value, bit 1 presents extra,
// bit 2 clear presents tail. The 8-bit variant allows 0..250 and the 16-bit variant 0..60000.
static void check_variant_pair(void) {
    btsig_presence_contract value;
    const uint8_t narrow[] = {0x00, 0x2A, 0x07};
    memset(&value, 0xA5, sizeof value);
    assert(btsig_decode_presence_contract((btsig_bytes){narrow, sizeof narrow}, NULL, &value).status == BTSIG_OK);
    assert(value.value == 0x2A && value.extra == 0 && value.tail == 7);
    uint8_t out[8] = {0};
    size_t written = 0;
    assert(btsig_encode_presence_contract(BTSIG_OK, &value, out, sizeof out, &written).status == BTSIG_OK);
    assert(written == sizeof narrow && memcmp(out, narrow, sizeof narrow) == 0);

    const uint8_t wide[] = {0x07, 0x34, 0x12, 0x78, 0x56};
    assert(btsig_decode_presence_contract((btsig_bytes){wide, sizeof wide}, NULL, &value).status == BTSIG_OK);
    assert(value.value == 0x1234 && value.extra == 0x5678 && value.tail == 0);
    assert(btsig_encode_presence_contract(BTSIG_OK, &value, out, sizeof out, &written).status == BTSIG_OK);
    assert(written == sizeof wide && memcmp(out, wide, sizeof wide) == 0);
}

static void check_variant_limits(void) {
    btsig_presence_contract value;
    memset(&value, 0xA5, sizeof value);
    const btsig_presence_contract before = value;
    const uint8_t narrow_high[] = {0x00, 0xFB, 0x07};
    assert(btsig_decode_presence_contract((btsig_bytes){narrow_high, sizeof narrow_high}, NULL, &value).status ==
           BTSIG_OUT_OF_RANGE);
    const uint8_t wide_high[] = {0x01, 0x61, 0xEA, 0x07};
    assert(btsig_decode_presence_contract((btsig_bytes){wide_high, sizeof wide_high}, NULL, &value).status ==
           BTSIG_OUT_OF_RANGE);
    assert(memcmp(&value, &before, sizeof value) == 0);
    // 251 is valid for the 16-bit variant only.
    const uint8_t wide_251[] = {0x01, 0xFB, 0x00, 0x07};
    assert(btsig_decode_presence_contract((btsig_bytes){wide_251, sizeof wide_251}, NULL, &value).status == BTSIG_OK);
    assert(value.value == 251);
    uint8_t out[8] = {0};
    size_t written = 0;
    value.value = 251;
    value.extra = 0;
    value.tail = 0;
    memset(&value.flags, 0, sizeof value.flags);
    assert(btsig_encode_presence_contract(BTSIG_OK, &value, out, sizeof out, &written).status == BTSIG_OUT_OF_RANGE);
    value.value = 10;
    assert(btsig_encode_presence_contract(BTSIG_OK, &value, out, 2, &written).status == BTSIG_BUFFER_TOO_SMALL);
}

int main(void) {
    check_rsc_measurement();
    check_rsc_length_errors();
    check_variant_pair();
    check_variant_limits();
    puts("presence: OK");
    return 0;
}
