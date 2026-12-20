#include "btsig/object_type.h"

#include <stdio.h>
#include <string.h>

#define CHECK(condition)                                                                                               \
    do {                                                                                                               \
        if (!(condition)) {                                                                                            \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #condition);                                            \
            return 1;                                                                                                  \
        }                                                                                                              \
    } while (0)

// 0000180D-0000-1000-8000-00805F9B34FB, least significant octet first.
static const uint8_t heart_rate_128[16] = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                           0x00, 0x10, 0x00, 0x00, 0x0D, 0x18, 0x00, 0x00};
// A vendor UUID that is not on the Bluetooth_Base_UUID.
static const uint8_t vendor_128[16] = {0x10, 0x32, 0x54, 0x76, 0x98, 0xBA, 0xDC, 0xFE,
                                       0xEF, 0xCD, 0xAB, 0x89, 0x67, 0x45, 0x23, 0x01};

static int check_round_trip_16(void) {
    const uint8_t wire[2] = {0x0D, 0x18};
    btsig_object_type value;
    memset(&value, 0xA5, sizeof value);
    CHECK(btsig_decode_object_type((btsig_bytes){wire, sizeof wire}, NULL, &value).status == BTSIG_OK);
    CHECK(value.object_type.kind == BTSIG_UUID_KIND_16);
    CHECK(value.object_type.as.u16 == 0x180D);
    uint8_t out[16] = {0};
    size_t written = 0;
    CHECK(btsig_encode_object_type(BTSIG_OK, &value, out, sizeof out, &written).status == BTSIG_OK);
    CHECK(written == sizeof wire && memcmp(out, wire, sizeof wire) == 0);
    return 0;
}

static int check_round_trip_128(void) {
    btsig_object_type value;
    CHECK(btsig_decode_object_type((btsig_bytes){vendor_128, sizeof vendor_128}, NULL, &value).status == BTSIG_OK);
    CHECK(value.object_type.kind == BTSIG_UUID_KIND_128);
    CHECK(memcmp(value.object_type.as.u128, vendor_128, sizeof vendor_128) == 0);
    uint8_t out[16] = {0};
    size_t written = 0;
    CHECK(btsig_encode_object_type(BTSIG_OK, &value, out, sizeof out, &written).status == BTSIG_OK);
    CHECK(written == sizeof vendor_128 && memcmp(out, vendor_128, sizeof vendor_128) == 0);
    return 0;
}

static int check_lengths_and_buffers(void) {
    const uint8_t three[3] = {1, 2, 3};
    btsig_object_type value;
    memset(&value, 0, sizeof value);
    CHECK(btsig_decode_object_type((btsig_bytes){three, sizeof three}, NULL, &value).status == BTSIG_LENGTH_MISMATCH);
    CHECK(btsig_decode_object_type((btsig_bytes){NULL, 0}, NULL, &value).status == BTSIG_LENGTH_MISMATCH);
    uint8_t out[16];
    size_t written = 0;
    value.object_type.kind = BTSIG_UUID_KIND_128;
    CHECK(btsig_encode_object_type(BTSIG_OK, &value, out, 15, &written).status == BTSIG_BUFFER_TOO_SMALL);
    value.object_type.kind = (btsig_uuid_kind)7;
    CHECK(btsig_encode_object_type(BTSIG_OK, &value, out, sizeof out, &written).status == BTSIG_OUT_OF_RANGE);
    return 0;
}

static int check_equality(void) {
    btsig_uuid short_uuid = {BTSIG_UUID_KIND_16, {.u16 = 0x180D}};
    btsig_uuid long_uuid = {.kind = BTSIG_UUID_KIND_128};
    memcpy(long_uuid.as.u128, heart_rate_128, sizeof heart_rate_128);
    btsig_uuid other = {BTSIG_UUID_KIND_16, {.u16 = 0x180E}};
    btsig_uuid vendor = {.kind = BTSIG_UUID_KIND_128};
    memcpy(vendor.as.u128, vendor_128, sizeof vendor_128);
    CHECK(btsig_uuid_equal(&short_uuid, &long_uuid));
    CHECK(btsig_uuid_equal(&long_uuid, &short_uuid));
    CHECK(!btsig_uuid_equal(&other, &long_uuid));
    CHECK(!btsig_uuid_equal(&short_uuid, &vendor));
    // Same octets as 0000180D-0000-1000-8000-00805F9B34FB except octet 14, so it is not on the base.
    btsig_uuid off_base = long_uuid;
    off_base.as.u128[14] = 0x01;
    CHECK(!btsig_uuid_equal(&short_uuid, &off_base));
    btsig_uuid same_short = short_uuid;
    CHECK(btsig_uuid_equal(&short_uuid, &same_short));
    CHECK(btsig_uuid_equal(&long_uuid, &long_uuid));
    CHECK(!btsig_uuid_equal(&long_uuid, &vendor));
    return 0;
}

int main(void) {
    if (check_round_trip_16() != 0 || check_round_trip_128() != 0 || check_lengths_and_buffers() != 0 ||
        check_equality() != 0) {
        return 1;
    }
    puts("uuid: OK");
    return 0;
}
