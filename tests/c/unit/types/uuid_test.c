#include "btsig/types/uuid.h"

#include <setjmp.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

// cmocka uses setjmp and variadic types supplied above.
#include <cmocka.h>

_Static_assert(BTSIG_UUID_KIND_16 == 0, "16-bit kind stays 0");
_Static_assert(BTSIG_UUID_KIND_128 == 1, "128-bit kind stays 1");
_Static_assert(BTSIG_UUID_KIND_32 == 2, "32-bit kind is 2");

// 12345678-0000-1000-8000-00805F9B34FB, least significant octet first.
// 0x12345678 * 2^96 + Bluetooth_Base_UUID 00000000-0000-1000-8000-00805F9B34FB
// (Core Specification 6.3, Volume 3, Part B, Section 2.5.1).
static const uint8_t k_alias_12345678[BTSIG_UUID128_OCTETS] = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                                               0x00, 0x10, 0x00, 0x00, 0x78, 0x56, 0x34, 0x12};
// 00005678-0000-1000-8000-00805F9B34FB. Zero-extend 16-bit 0x5678 to 32 bits.
static const uint8_t k_alias_00005678[BTSIG_UUID128_OCTETS] = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                                               0x00, 0x10, 0x00, 0x00, 0x78, 0x56, 0x00, 0x00};
// FFFFFFFF-0000-1000-8000-00805F9B34FB.
static const uint8_t k_alias_ffffffff[BTSIG_UUID128_OCTETS] = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                                               0x00, 0x10, 0x00, 0x00, 0xFF, 0xFF, 0xFF, 0xFF};
// 00010000-0000-1000-8000-00805F9B34FB. One above the 16-bit range.
static const uint8_t k_alias_00010000[BTSIG_UUID128_OCTETS] = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                                               0x00, 0x10, 0x00, 0x00, 0x00, 0x00, 0x01, 0x00};
// Bluetooth_Base_UUID itself: the expansion of alias 0.
static const uint8_t k_base[BTSIG_UUID128_OCTETS] = {0xFB, 0x34, 0x9B, 0x5F, 0x80, 0x00, 0x00, 0x80,
                                                     0x00, 0x10, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};

enum {
    k_value_12345678 = 0x12345678,
    k_value_00005678 = 0x00005678,
    k_value_00010000 = 0x00010000,
    k_low_5678 = 0x5678,
};

static btsig_uuid uuid16(btsig_uuid16 value) {
    btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_16, .as.u16 = value};
    return uuid;
}

static btsig_uuid uuid32(btsig_uuid32 value) {
    btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_32, .as.u32 = value};
    return uuid;
}

static btsig_uuid uuid128(const uint8_t octets[BTSIG_UUID128_OCTETS]) {
    btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_128};
    memcpy(uuid.as.u128, octets, BTSIG_UUID128_OCTETS);
    return uuid;
}

static void test_uuid32_wire_round_trip(void** state) {
    const uint8_t wire[] = {0x78, 0x56, 0x34, 0x12};
    const uint8_t zeros[BTSIG_UUID32_OCTETS] = {0, 0, 0, 0};
    const uint8_t max_octets[BTSIG_UUID32_OCTETS] = {0xFF, 0xFF, 0xFF, 0xFF};
    const uint8_t just_outside[BTSIG_UUID32_OCTETS] = {0x00, 0x00, 0x01, 0x00};
    uint8_t out[BTSIG_UUID32_OCTETS + 1] = {0xA5, 0xA5, 0xA5, 0xA5, 0xA5};
    (void)state;

    assert_int_equal(btsig_uuid32_read(wire), k_value_12345678);
    btsig_uuid32_write(k_value_12345678, out);
    assert_memory_equal(out, wire, sizeof wire);
    assert_int_equal(out[BTSIG_UUID32_OCTETS], 0xA5);

    assert_int_equal(btsig_uuid32_read(zeros), 0);
    btsig_uuid32_write(0, out);
    assert_memory_equal(out, zeros, sizeof zeros);
    assert_int_equal(out[BTSIG_UUID32_OCTETS], 0xA5);

    assert_int_equal(btsig_uuid32_read(max_octets), UINT32_MAX);
    btsig_uuid32_write(UINT32_MAX, out);
    assert_memory_equal(out, max_octets, sizeof max_octets);

    assert_int_equal(btsig_uuid32_read(just_outside), k_value_00010000);
    btsig_uuid32_write(k_value_00010000, out);
    assert_memory_equal(out, just_outside, sizeof just_outside);
}

static void test_uuid32_wire_distinct_octets(void** state) {
    const uint8_t wire[] = {0x78, 0x56, 0x34, 0x12};
    const uint8_t first_octet[] = {0x79, 0x56, 0x34, 0x12};
    const uint8_t last_octet[] = {0x78, 0x56, 0x34, 0x13};
    const uint8_t zeros[BTSIG_UUID32_OCTETS] = {0, 0, 0, 0};
    (void)state;

    assert_int_not_equal(btsig_uuid32_read(first_octet), btsig_uuid32_read(wire));
    assert_int_not_equal(btsig_uuid32_read(last_octet), btsig_uuid32_read(wire));
    assert_int_not_equal(btsig_uuid32_read(zeros), k_value_12345678);
}

static void test_uuid32_expand(void** state) {
    const btsig_uuid wide = uuid32(k_value_12345678);
    const btsig_uuid zero = uuid32(0);
    const btsig_uuid max = uuid32(UINT32_MAX);
    const btsig_uuid above = uuid32(k_value_00010000);
    const btsig_uuid low = uuid32(k_value_00005678);
    const btsig_uuid short_uuid = uuid16(k_low_5678);
    btsig_uuid128 out = {0};
    btsig_uuid128 short_out = {0};
    (void)state;

    btsig_uuid_expand(&wide, out);
    assert_memory_equal(out, k_alias_12345678, sizeof out);
    btsig_uuid_expand(&zero, out);
    assert_memory_equal(out, k_base, sizeof out);
    btsig_uuid_expand(&max, out);
    assert_memory_equal(out, k_alias_ffffffff, sizeof out);
    btsig_uuid_expand(&above, out);
    assert_memory_equal(out, k_alias_00010000, sizeof out);
    btsig_uuid_expand(&low, out);
    btsig_uuid_expand(&short_uuid, short_out);
    assert_memory_equal(out, k_alias_00005678, sizeof out);
    assert_memory_equal(short_out, k_alias_00005678, sizeof short_out);
    btsig_uuid_expand(&wide, out);
    assert_memory_not_equal(out, k_alias_00005678, sizeof out);
}

static void test_uuid32_equal_each_kind(void** state) {
    btsig_uuid left = uuid32(k_value_12345678);
    btsig_uuid right = uuid32(k_value_12345678);
    const btsig_uuid other32 = uuid32(k_value_12345678 + 1);
    const btsig_uuid zero_extended = uuid32(k_value_00005678);
    const btsig_uuid same16 = uuid16(k_low_5678);
    const btsig_uuid other16 = uuid16(k_low_5678 + 1);
    const btsig_uuid expanded = uuid128(k_alias_12345678);
    const btsig_uuid other128 = uuid128(k_alias_00005678);
    (void)state;

    memset(&left, 0x11, sizeof left);
    memset(&right, 0x22, sizeof right);
    left.kind = BTSIG_UUID_KIND_32;
    right.kind = BTSIG_UUID_KIND_32;
    left.as.u32 = k_value_12345678;
    right.as.u32 = k_value_12345678;
    assert_true(btsig_uuid_equal(&left, &right));
    assert_false(btsig_uuid_equal(&left, &other32));

    assert_true(btsig_uuid_equal(&zero_extended, &same16));
    assert_true(btsig_uuid_equal(&same16, &zero_extended));
    assert_false(btsig_uuid_equal(&zero_extended, &other16));
    assert_false(btsig_uuid_equal(&left, &same16));

    assert_true(btsig_uuid_equal(&left, &expanded));
    assert_true(btsig_uuid_equal(&expanded, &left));
    assert_false(btsig_uuid_equal(&left, &other128));
    assert_false(btsig_uuid_equal(&other128, &left));
}

static void test_uuid32_nonzero_upper_not_16(void** state) {
    const btsig_uuid wide = uuid32(k_value_12345678);
    const btsig_uuid just_outside = uuid32(k_value_00010000);
    const btsig_uuid upper_only = uuid32(UINT32_C(0xFFFF0000));
    uint32_t alias = 0;
    (void)state;

    for (alias = 0; alias <= UINT16_MAX; alias++) {
        const btsig_uuid short_uuid = uuid16((btsig_uuid16)alias);
        assert_false(btsig_uuid_equal(&wide, &short_uuid));
        assert_false(btsig_uuid_equal(&short_uuid, &wide));
        assert_false(btsig_uuid_equal(&just_outside, &short_uuid));
        assert_false(btsig_uuid_equal(&upper_only, &short_uuid));
    }
}

static void test_uuid128_off_base_not_32(void** state) {
    uint8_t off_base_octets[BTSIG_UUID128_OCTETS];
    btsig_uuid off_base;
    const btsig_uuid matching_alias = uuid32(k_value_12345678);
    const btsig_uuid zero = uuid32(0);
    const btsig_uuid max = uuid32(UINT32_MAX);
    (void)state;

    memcpy(off_base_octets, k_alias_12345678, sizeof off_base_octets);
    off_base_octets[BTSIG_BASE_UUID_16_OFFSET - 1] = 0x01;
    off_base = uuid128(off_base_octets);
    assert_false(btsig_uuid128_on_base(off_base_octets));
    assert_false(btsig_uuid_equal(&matching_alias, &off_base));
    assert_false(btsig_uuid_equal(&off_base, &matching_alias));
    assert_false(btsig_uuid_equal(&zero, &off_base));
    assert_false(btsig_uuid_equal(&off_base, &zero));
    assert_false(btsig_uuid_equal(&max, &off_base));
    assert_false(btsig_uuid_equal(&off_base, &max));
}

static void test_uuid128_nonzero_upper_not_16(void** state) {
    const btsig_uuid expanded = uuid128(k_alias_12345678);
    const btsig_uuid low = uuid16(k_low_5678);
    const btsig_uuid zero16 = uuid16(0);
    const btsig_uuid max16 = uuid16(UINT16_MAX);
    const btsig_uuid on_base = uuid128(k_alias_00005678);
    (void)state;

    assert_false(btsig_uuid128_on_base(k_alias_12345678));
    assert_false(btsig_uuid_equal(&low, &expanded));
    assert_false(btsig_uuid_equal(&expanded, &low));
    assert_false(btsig_uuid_equal(&zero16, &expanded));
    assert_false(btsig_uuid_equal(&max16, &expanded));
    assert_true(btsig_uuid128_on_base(k_alias_00005678));
    assert_true(btsig_uuid_equal(&low, &on_base));
    assert_true(btsig_uuid_equal(&on_base, &low));
}

static void test_uuid_as_uuid16_aliases(void** state) {
    const btsig_uuid short_uuid = uuid16(k_low_5678);
    const btsig_uuid zero_extended = uuid32(k_value_00005678);
    const btsig_uuid wide = uuid32(k_value_12345678);
    const btsig_uuid just_outside = uuid32(k_value_00010000);
    const btsig_uuid on_base = uuid128(k_alias_00005678);
    const btsig_uuid off_base = uuid128(k_alias_12345678);
    uint16_t value = 0;
    (void)state;

    assert_true(btsig_uuid_as_uuid16(&short_uuid, &value));
    assert_int_equal(value, k_low_5678);
    assert_true(btsig_uuid_as_uuid16(&zero_extended, &value));
    assert_int_equal(value, k_low_5678);
    assert_true(btsig_uuid_as_uuid16(&on_base, &value));
    assert_int_equal(value, k_low_5678);
    assert_false(btsig_uuid_as_uuid16(&wide, &value));
    assert_false(btsig_uuid_as_uuid16(&just_outside, &value));
    assert_false(btsig_uuid_as_uuid16(&off_base, &value));
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_uuid32_wire_round_trip),
        cmocka_unit_test(test_uuid32_wire_distinct_octets),
        cmocka_unit_test(test_uuid32_expand),
        cmocka_unit_test(test_uuid32_equal_each_kind),
        cmocka_unit_test(test_uuid32_nonzero_upper_not_16),
        cmocka_unit_test(test_uuid128_off_base_not_32),
        cmocka_unit_test(test_uuid128_nonzero_upper_not_16),
        cmocka_unit_test(test_uuid_as_uuid16_aliases),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
