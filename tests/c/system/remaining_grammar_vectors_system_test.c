#include "btsig/alert_level.h"
#include "btsig/alert_notification_control_point.h"
#include "btsig/cgm_feature.h"
#include "btsig/csc_measurement.h"
#include "btsig/current_time.h"
#include "btsig/day_date_time.h"
#include "btsig/day_of_week.h"
#include "btsig/dst_offset.h"
#include "btsig/enumerations.h"
#include "btsig/exact_time_256.h"
#include "btsig/first_use_date.h"
#include "btsig/gap_peripheral_preferred_connection_parameters.h"
#include "btsig/gender.h"
#include "btsig/local_time_information.h"
#include "btsig/ringer_control_point.h"
#include "btsig/ringer_setting.h"
#include "btsig/time_update_control_point.h"
#include "btsig/time_update_state.h"
#include "btsig/time_with_dst.h"
#include "btsig/track_duration.h"
#include "btsig/track_position.h"

#include "test_support.h"

enum {
    year_2024 = 2024,
    month_december = 12,
    day_22 = 22,
    hour_4 = 4,
    minute_3 = 3,
    second_1 = 1,
    date_part_unknown = 0,
    time_zone_unknown = -128,
    fraction_128 = 128,
    cgm_octets = 6,
    csc_wheel_octets = 7,
    current_time_octets = 10,
    exact_time_octets = 9,
    ppcp_octets = 8,
};

static const double event_time_epsilon = 1e-12;

static void test_alert_level_round_trip_and_rejects_reserved(void** state) {
    const uint8_t mild[] = {0x01};
    const uint8_t reserved[] = {0x03};
    btsig_alert_level value = {0};
    uint8_t encoded[sizeof mild] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_alert_level()->identity.uuid, 0x2A06);
    btsig_test_assert_error(btsig_decode_alert_level((btsig_bytes){mild, sizeof mild}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.alert_level, BTSIG_ALERT_LEVEL_VALUE_MILD_ALERT);
    btsig_test_assert_error(btsig_encode_alert_level(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, mild, sizeof mild);
    btsig_test_assert_error(btsig_decode_alert_level((btsig_bytes){reserved, sizeof reserved}, NULL, &value),
                            BTSIG_OUT_OF_RANGE);
}

static void test_day_of_week_and_gender_round_trip(void** state) {
    const uint8_t monday[] = {0x01};
    const uint8_t female[] = {0x01};
    const uint8_t reserved_day[] = {0x08};
    btsig_day_of_week day = {0};
    btsig_gender gender = {0};
    uint8_t encoded[1] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_day_of_week()->identity.uuid, 0x2A09);
    btsig_test_assert_error(btsig_decode_day_of_week((btsig_bytes){monday, sizeof monday}, NULL, &day), BTSIG_OK);
    assert_int_equal(day.day_of_week, BTSIG_DAY_DATE_TIME_DAY_OF_WEEK_MONDAY);
    btsig_test_assert_error(btsig_encode_day_of_week(&day, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, monday, sizeof monday);
    btsig_test_assert_error(btsig_decode_day_of_week((btsig_bytes){reserved_day, sizeof reserved_day}, NULL, &day),
                            BTSIG_OUT_OF_RANGE);

    assert_int_equal(btsig_characteristic_descriptor_gender()->identity.uuid, 0x2A8C);
    btsig_test_assert_error(btsig_decode_gender((btsig_bytes){female, sizeof female}, NULL, &gender), BTSIG_OK);
    assert_int_equal(gender.gender, BTSIG_GENDER_VALUE_FEMALE);
    written = 0;
    btsig_test_assert_error(btsig_encode_gender(&gender, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, female, sizeof female);
}

static void test_dst_offset_and_local_time_vectors(void** state) {
    const uint8_t daylight[] = {0x04};
    const uint8_t unknown_zone[] = {0x80, 0xFF};
    const uint8_t unknown_zone_daylight[] = {0x80, 0x04};
    const uint8_t utc_standard[] = {0x00, 0x00};
    btsig_dst_offset offset = {0};
    btsig_local_time_information local = {.time_zone = 4, .dst_offset = 0};
    uint8_t encoded[2] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_dst_offset()->identity.uuid, 0x2A0D);
    btsig_test_assert_error(btsig_decode_dst_offset((btsig_bytes){daylight, sizeof daylight}, NULL, &offset), BTSIG_OK);
    assert_int_equal(offset.dst_offset, BTSIG_DST_OFFSET_DST_OFFSET_DAYLIGHT_TIME);
    btsig_test_assert_error(btsig_encode_dst_offset(&offset, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, daylight, sizeof daylight);

    assert_int_equal(btsig_characteristic_descriptor_local_time_information()->identity.uuid, 0x2A0F);
    btsig_test_assert_error(
        btsig_decode_local_time_information((btsig_bytes){unknown_zone, sizeof unknown_zone}, NULL, &local),
        BTSIG_NOT_KNOWN);
    assert_int_equal(local.time_zone, time_zone_unknown);
    assert_int_equal(local.dst_offset, BTSIG_DST_OFFSET_DST_OFFSET_DST_OFFSET_UNKNOWN);
    btsig_test_assert_error(
        btsig_decode_local_time_information((btsig_bytes){utc_standard, sizeof utc_standard}, NULL, &local), BTSIG_OK);
    assert_int_equal(local.time_zone, 0);
    assert_int_equal(local.dst_offset, BTSIG_DST_OFFSET_DST_OFFSET_STANDARD_TIME);
    written = 0;
    btsig_test_assert_error(btsig_encode_local_time_information(&local, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, utc_standard, sizeof utc_standard);
    written = 0;
    local.dst_offset = BTSIG_DST_OFFSET_DST_OFFSET_DAYLIGHT_TIME;
    btsig_test_assert_error(
        btsig_encode_sentinel_local_time_information(BTSIG_NOT_KNOWN, &local, encoded, sizeof encoded, &written),
        BTSIG_OK);
    assert_memory_equal(encoded, unknown_zone_daylight, sizeof unknown_zone_daylight);
}

static void test_ringer_and_time_update_enumerations(void** state) {
    const uint8_t silent_mode[] = {0x01};
    const uint8_t reserved_ringer[] = {0x00};
    const uint8_t ringer_normal[] = {0x01};
    const uint8_t get_update[] = {0x01};
    const uint8_t pending_timeout[] = {0x01, 0x04};
    btsig_ringer_control_point control = {0};
    btsig_ringer_setting setting = {0};
    btsig_time_update_control_point update = {0};
    btsig_time_update_state state_value = {0};
    uint8_t encoded[2] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(
        btsig_decode_ringer_control_point((btsig_bytes){silent_mode, sizeof silent_mode}, NULL, &control), BTSIG_OK);
    assert_int_equal(control.ringer_control_point, BTSIG_RINGER_CONTROL_POINT_VALUE_SILENT_MODE);
    btsig_test_assert_error(btsig_encode_ringer_control_point(&control, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, silent_mode, sizeof silent_mode);
    btsig_test_assert_error(
        btsig_decode_ringer_control_point((btsig_bytes){reserved_ringer, sizeof reserved_ringer}, NULL, &control),
        BTSIG_OUT_OF_RANGE);

    btsig_test_assert_error(
        btsig_decode_ringer_setting((btsig_bytes){ringer_normal, sizeof ringer_normal}, NULL, &setting), BTSIG_OK);
    assert_int_equal(setting.ringer_setting, BTSIG_RINGER_SETTING_VALUE_RINGER_NORMAL);
    written = 0;
    btsig_test_assert_error(btsig_encode_ringer_setting(&setting, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, ringer_normal, sizeof ringer_normal);

    btsig_test_assert_error(
        btsig_decode_time_update_control_point((btsig_bytes){get_update, sizeof get_update}, NULL, &update), BTSIG_OK);
    assert_int_equal(update.time_update_control_point, BTSIG_TIME_UPDATE_CONTROL_POINT_VALUE_GET_REFERENCE_UPDATE);
    written = 0;
    btsig_test_assert_error(btsig_encode_time_update_control_point(&update, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, get_update, sizeof get_update);

    btsig_test_assert_error(
        btsig_decode_time_update_state((btsig_bytes){pending_timeout, sizeof pending_timeout}, NULL, &state_value),
        BTSIG_OK);
    assert_int_equal(state_value.current_state, BTSIG_CURRENT_STATE_UPDATE_PENDING);
    assert_int_equal(state_value.result, BTSIG_RESULT_TIMEOUT);
    written = 0;
    btsig_test_assert_error(btsig_encode_time_update_state(&state_value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, pending_timeout, sizeof pending_timeout);
}

static void test_alert_notification_control_point_round_trip(void** state) {
    const uint8_t wire[] = {0x04, 0x02};
    btsig_alert_notification_control_point value = {0};
    uint8_t encoded[sizeof wire] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_alert_notification_control_point()->identity.uuid, 0x2A44);
    btsig_test_assert_error(
        btsig_decode_alert_notification_control_point((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.command_id, BTSIG_COMMAND_ID_NOTIFY_NEW_INCOMING_ALERT_IMMEDIATELY);
    assert_int_equal(value.category_id, 2);
    btsig_test_assert_error(btsig_encode_alert_notification_control_point(&value, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_day_date_time_and_exact_time_vectors(void** state) {
    const uint8_t day_date[] = {0xE8, 0x07, month_december, day_22, hour_4, minute_3, second_1, 0x01};
    const uint8_t exact[] = {0xE8, 0x07, month_december, day_22, hour_4, minute_3, second_1, 0x01, fraction_128};
    const uint8_t unknown_year[] = {0x00, 0x00, month_december, day_22, hour_4, minute_3, second_1, 0x01};
    const uint8_t unknown_date[] = {0x00, 0x00, 0x00, 0x00, hour_4, minute_3, second_1, 0x01};
    btsig_day_date_time day = {0};
    btsig_exact_time_256 exact_value = {0};
    uint8_t encoded[exact_time_octets] = {0};
    size_t written = 0;
    (void)state;

    btsig_test_assert_error(btsig_decode_day_date_time((btsig_bytes){day_date, sizeof day_date}, NULL, &day), BTSIG_OK);
    assert_int_equal(day.date_time_year, year_2024);
    assert_int_equal(day.day_of_week, BTSIG_DAY_DATE_TIME_DAY_OF_WEEK_MONDAY);
    btsig_test_assert_error(btsig_encode_day_date_time(&day, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, day_date, sizeof day_date);
    btsig_test_assert_error(btsig_decode_day_date_time((btsig_bytes){unknown_year, sizeof unknown_year}, NULL, &day),
                            BTSIG_NOT_KNOWN);
    /* Shared not-known meanings stamp only fields that already hold the sentinel raw. */
    day.date_time_year = date_part_unknown;
    day.date_time_month = date_part_unknown;
    day.date_time_day = date_part_unknown;
    day.date_time_hours = hour_4;
    day.date_time_minutes = minute_3;
    day.date_time_seconds = second_1;
    day.day_of_week = BTSIG_DAY_DATE_TIME_DAY_OF_WEEK_MONDAY;
    written = 0;
    btsig_test_assert_error(
        btsig_encode_sentinel_day_date_time(BTSIG_NOT_KNOWN, &day, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, unknown_date, sizeof unknown_date);

    btsig_test_assert_error(btsig_decode_exact_time_256((btsig_bytes){exact, sizeof exact}, NULL, &exact_value),
                            BTSIG_OK);
    assert_int_equal(exact_value.fractions256, fraction_128);
    written = 0;
    btsig_test_assert_error(btsig_encode_exact_time_256(&exact_value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof exact);
    assert_memory_equal(encoded, exact, sizeof exact);
}

static void test_current_time_and_time_with_dst_vectors(void** state) {
    const uint8_t current[] = {0xE8,     0x07,     month_december, day_22,       hour_4,
                               minute_3, second_1, 0x01,           fraction_128, 0x01};
    const uint8_t with_dst[] = {0xE8, 0x07, month_december, day_22, hour_4, minute_3, second_1, 0x04};
    btsig_current_time time = {0};
    btsig_time_with_dst dst = {0};
    uint8_t encoded[current_time_octets] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_current_time()->identity.uuid, 0x2A2B);
    btsig_test_assert_error(btsig_decode_current_time((btsig_bytes){current, sizeof current}, NULL, &time), BTSIG_OK);
    assert_int_equal(time.exact_time_256_day_date_time_date_time_year, year_2024);
    assert_int_equal(time.adjust_reason, BTSIG_ADJUST_REASON_MANUAL_TIME_UPDATE);
    btsig_test_assert_error(btsig_encode_current_time(&time, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, current, sizeof current);

    btsig_test_assert_error(btsig_decode_time_with_dst((btsig_bytes){with_dst, sizeof with_dst}, NULL, &dst), BTSIG_OK);
    assert_int_equal(dst.dst_offset, BTSIG_DST_OFFSET_DST_OFFSET_DAYLIGHT_TIME);
    written = 0;
    btsig_test_assert_error(btsig_encode_time_with_dst(&dst, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof with_dst);
    assert_memory_equal(encoded, with_dst, sizeof with_dst);
}

static void test_csc_measurement_optional_wheel_data(void** state) {
    const uint8_t wheel[] = {0x01, 0x10, 0x00, 0x00, 0x00, 0x00, 0x04};
    btsig_csc_measurement value = {0};
    uint8_t encoded[csc_wheel_octets] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_csc_measurement()->identity.uuid, 0x2A5B);
    btsig_test_assert_error(btsig_decode_csc_measurement((btsig_bytes){wheel, sizeof wheel}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.flags, BTSIG_CSC_MEASUREMENT_FLAGS_WHEEL_REVOLUTION_DATA_PRESENT);
    assert_int_equal(value.wheel_revolution_data_cumulative_wheel_revolutions, 16);
    assert_float_equal(value.wheel_revolution_data_last_wheel_event_time, 1.0, event_time_epsilon);
    assert_int_equal(value.crank_revolution_data_cumulative_crank_revolutions, 0);
    btsig_test_assert_error(btsig_encode_csc_measurement(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_int_equal(written, sizeof wheel);
    assert_memory_equal(encoded, wheel, sizeof wheel);
}

static void test_cgm_feature_packs_type_in_the_least_significant_nibble(void** state) {
    const uint8_t wire[] = {0x01, 0x00, 0x00, 0x11, 0xFF, 0xFF};
    btsig_cgm_feature value = {0};
    uint8_t encoded[cgm_octets] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_cgm_feature()->identity.uuid, 0x2AA8);
    btsig_test_assert_error(btsig_decode_cgm_feature((btsig_bytes){wire, sizeof wire}, NULL, &value), BTSIG_OK);
    assert_int_equal(value.cgm_feature, BTSIG_CGM_FEATURE_VALUE_CALIBRATION_SUPPORTED);
    assert_int_equal(value.cgm_type_sample_location_type, BTSIG_CGM_TYPE_SAMPLE_LOCATION_TYPE_CAPILLARY_WHOLE_BLOOD);
    assert_int_equal(value.cgm_type_sample_location_sample_location,
                     BTSIG_CGM_TYPE_SAMPLE_LOCATION_SAMPLE_LOCATION_FINGER);
    assert_int_equal(value.e2e_crc, 0xFFFF);
    btsig_test_assert_error(btsig_encode_cgm_feature(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, wire, sizeof wire);
}

static void test_first_use_date_not_configured_and_measurement(void** state) {
    const uint8_t unset[] = {0x00, 0x00};
    const uint8_t day_one[] = {0x01, 0x00};
    btsig_first_use_date value = {.first_use_date = 9};
    uint8_t encoded[sizeof day_one] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_first_use_date()->identity.uuid, 0x2C0E);
    btsig_test_assert_error(btsig_decode_first_use_date((btsig_bytes){unset, sizeof unset}, NULL, &value),
                            BTSIG_NOT_CONFIGURED);
    assert_int_equal(value.first_use_date, 9);
    btsig_test_assert_error(
        btsig_encode_sentinel_first_use_date(BTSIG_NOT_CONFIGURED, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, unset, sizeof unset);
    btsig_test_assert_error(btsig_decode_first_use_date((btsig_bytes){day_one, sizeof day_one}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.first_use_date, 1);
    written = 0;
    btsig_test_assert_error(btsig_encode_first_use_date(&value, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, day_one, sizeof day_one);
}

static void test_preferred_connection_parameters_sentinel_and_range(void** state) {
    const uint8_t requested[] = {0x06, 0x00, 0x0C, 0x00, 0x00, 0x00, 0x0A, 0x00};
    const uint8_t unspecified[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
    btsig_gap_peripheral_preferred_connection_parameters value = {0};
    uint8_t encoded[ppcp_octets] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_gap_peripheral_preferred_connection_parameters()->identity.uuid,
                     0x2A04);
    btsig_test_assert_error(btsig_decode_gap_peripheral_preferred_connection_parameters(
                                (btsig_bytes){requested, sizeof requested}, NULL, &value),
                            BTSIG_OK);
    assert_int_equal(value.interval_min, 6);
    assert_int_equal(value.interval_max, 12);
    assert_int_equal(value.timeout, 10);
    btsig_test_assert_error(
        btsig_encode_gap_peripheral_preferred_connection_parameters(&value, encoded, sizeof encoded, &written),
        BTSIG_OK);
    assert_memory_equal(encoded, requested, sizeof requested);
    btsig_test_assert_error(btsig_decode_gap_peripheral_preferred_connection_parameters(
                                (btsig_bytes){unspecified, sizeof unspecified}, NULL, &value),
                            BTSIG_NOT_CONFIGURED);
    written = 0;
    btsig_test_assert_error(btsig_encode_sentinel_gap_peripheral_preferred_connection_parameters(
                                BTSIG_NOT_CONFIGURED, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, unspecified, sizeof unspecified);
}

static void test_track_position_and_duration_sentinels(void** state) {
    const uint8_t ticks[] = {0x64, 0x00, 0x00, 0x00};
    const uint8_t unavailable[] = {0xFF, 0xFF, 0xFF, 0xFF};
    btsig_track_position position = {.track_position = 7};
    btsig_track_duration duration = {.track_duration = 7};
    uint8_t encoded[sizeof ticks] = {0};
    size_t written = 0;
    (void)state;

    assert_int_equal(btsig_characteristic_descriptor_track_position()->identity.uuid, 0x2B99);
    btsig_test_assert_error(btsig_decode_track_position((btsig_bytes){ticks, sizeof ticks}, NULL, &position), BTSIG_OK);
    assert_int_equal(position.track_position, 100);
    btsig_test_assert_error(btsig_encode_track_position(&position, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, ticks, sizeof ticks);
    btsig_test_assert_error(
        btsig_decode_track_position((btsig_bytes){unavailable, sizeof unavailable}, NULL, &position),
        BTSIG_NOT_AVAILABLE);
    assert_int_equal(position.track_position, 100);
    written = 0;
    btsig_test_assert_error(
        btsig_encode_sentinel_track_position(BTSIG_NOT_AVAILABLE, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, unavailable, sizeof unavailable);

    assert_int_equal(btsig_characteristic_descriptor_track_duration()->identity.uuid, 0x2B98);
    btsig_test_assert_error(btsig_decode_track_duration((btsig_bytes){ticks, sizeof ticks}, NULL, &duration), BTSIG_OK);
    assert_int_equal(duration.track_duration, 100);
    written = 0;
    btsig_test_assert_error(btsig_encode_track_duration(&duration, encoded, sizeof encoded, &written), BTSIG_OK);
    assert_memory_equal(encoded, ticks, sizeof ticks);
    btsig_test_assert_error(
        btsig_decode_track_duration((btsig_bytes){unavailable, sizeof unavailable}, NULL, &duration), BTSIG_NOT_KNOWN);
    written = 0;
    btsig_test_assert_error(btsig_encode_sentinel_track_duration(BTSIG_NOT_KNOWN, encoded, sizeof encoded, &written),
                            BTSIG_OK);
    assert_memory_equal(encoded, unavailable, sizeof unavailable);
}

int main(void) {
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(test_alert_level_round_trip_and_rejects_reserved),
        cmocka_unit_test(test_day_of_week_and_gender_round_trip),
        cmocka_unit_test(test_dst_offset_and_local_time_vectors),
        cmocka_unit_test(test_ringer_and_time_update_enumerations),
        cmocka_unit_test(test_alert_notification_control_point_round_trip),
        cmocka_unit_test(test_day_date_time_and_exact_time_vectors),
        cmocka_unit_test(test_current_time_and_time_with_dst_vectors),
        cmocka_unit_test(test_csc_measurement_optional_wheel_data),
        cmocka_unit_test(test_cgm_feature_packs_type_in_the_least_significant_nibble),
        cmocka_unit_test(test_first_use_date_not_configured_and_measurement),
        cmocka_unit_test(test_preferred_connection_parameters_sentinel_and_range),
        cmocka_unit_test(test_track_position_and_duration_sentinels),
    };
    return cmocka_run_group_tests(tests, NULL, NULL);
}
