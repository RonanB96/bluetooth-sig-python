#include "btsig/service_membership/service_membership.h"
#include "btsig/types/uuid.h"

#include "test_support.h"

enum {
    environmental_sensing_uuid = 0x181A,
    battery_service_uuid = 0x180F,
    temperature_uuid = 0x2A6E,
    battery_level_uuid = 0x2A19,
    humidity_uuid = 0x2A6F,
    pressure_uuid = 0x2A6D,
    battery_level_status_uuid = 0x2BED,
    co2_concentration_uuid = 0x2B8C,
    voc_concentration_uuid = 0x2BE7,
};

static btsig_uuid uuid16(uint16_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = value}};
    return uuid;
}

static btsig_uuid uuid32(uint32_t value) {
    const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_32, .as = {.u32 = value}};
    return uuid;
}

static void test_helper_accepts_temperature_on_ess_and_battery_level_on_battery_service(void** state) {
    const btsig_uuid ess = uuid16(environmental_sensing_uuid);
    const btsig_uuid temperature = uuid16(temperature_uuid);
    const btsig_uuid battery_service = uuid16(battery_service_uuid);
    const btsig_uuid battery_level = uuid16(battery_level_uuid);
    const btsig_uuid humidity = uuid16(humidity_uuid);
    const btsig_uuid pressure = uuid16(pressure_uuid);
    const btsig_uuid battery_level_status = uuid16(battery_level_status_uuid);
    btsig_uuid ess_128 = {.kind = BTSIG_UUID_KIND_128};
    btsig_uuid temperature_128 = {.kind = BTSIG_UUID_KIND_128};
    (void)state;

    btsig_uuid_expand(&ess, ess_128.as.u128);
    btsig_uuid_expand(&temperature, temperature_128.as.u128);
    btsig_test_assert_error(btsig_service_permits_characteristic(&ess, &temperature), BTSIG_OK);
    btsig_test_assert_error(btsig_service_permits_characteristic(&ess_128, &temperature_128), BTSIG_OK);
    btsig_test_assert_error(btsig_service_permits_characteristic(&battery_service, &battery_level), BTSIG_OK);
    btsig_test_assert_error(btsig_service_permits_characteristic(&ess, &humidity), BTSIG_OK);
    btsig_test_assert_error(btsig_service_permits_characteristic(&ess, &pressure), BTSIG_OK);
    btsig_test_assert_error(btsig_service_permits_characteristic(&battery_service, &battery_level_status), BTSIG_OK);
}

static void test_helper_accepts_32_bit_alias_on_the_base_uuid(void** state) {
    const btsig_uuid ess32 = uuid32(environmental_sensing_uuid);
    const btsig_uuid temperature32 = uuid32(temperature_uuid);
    btsig_uuid ess128 = {.kind = BTSIG_UUID_KIND_128};
    btsig_uuid temperature128 = {.kind = BTSIG_UUID_KIND_128};
    (void)state;

    btsig_uuid_expand(&ess32, ess128.as.u128);
    btsig_uuid_expand(&temperature32, temperature128.as.u128);
    btsig_test_assert_error(btsig_service_permits_characteristic(&ess32, &temperature32), BTSIG_OK);
    btsig_test_assert_error(btsig_service_permits_characteristic(&ess128, &temperature128), BTSIG_OK);
}

static void test_helper_rejects_co2_and_voc_on_ess(void** state) {
    const btsig_uuid ess = uuid16(environmental_sensing_uuid);
    const btsig_uuid co2 = uuid16(co2_concentration_uuid);
    const btsig_uuid voc = uuid16(voc_concentration_uuid);
    (void)state;

    btsig_test_assert_error(btsig_service_permits_characteristic(&ess, &co2), BTSIG_OUT_OF_RANGE);
    btsig_test_assert_error(btsig_service_permits_characteristic(&ess, &voc), BTSIG_OUT_OF_RANGE);
}

static void test_helper_rejects_a_vendor_uuid_and_invalid_arguments(void** state) {
    const btsig_uuid ess = uuid16(environmental_sensing_uuid);
    const btsig_uuid temperature = uuid16(temperature_uuid);
    btsig_uuid vendor = {.kind = BTSIG_UUID_KIND_128};
    (void)state;

    vendor.as.u128[0] = 0x01;
    btsig_test_assert_error(btsig_service_permits_characteristic(&vendor, &temperature), BTSIG_OUT_OF_RANGE);
    btsig_test_assert_error(btsig_service_permits_characteristic(NULL, &temperature), BTSIG_INVALID_ARGUMENT);
    btsig_test_assert_error(btsig_service_permits_characteristic(&ess, NULL), BTSIG_INVALID_ARGUMENT);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_helper_accepts_temperature_on_ess_and_battery_level_on_battery_service),
        cmocka_unit_test(test_helper_accepts_32_bit_alias_on_the_base_uuid),
        cmocka_unit_test(test_helper_rejects_co2_and_voc_on_ess),
        cmocka_unit_test(test_helper_rejects_a_vendor_uuid_and_invalid_arguments),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
