#include "test_support.h"

void btsig_test_init_field(btsig_field_descriptor* field, btsig_value_kind kind, uint8_t wire, uint16_t offset) {
    *field = (btsig_field_descriptor){0};
    field->member.kind = kind;
    field->member.offset = offset;
    field->wire.type = wire;
    field->wire.presence = BTSIG_PRESENT_ALWAYS;
    field->scale = (btsig_scale_spec){1, 0, 0};
    field->limits.raw_minimum = INT64_MIN;
    field->limits.raw_maximum = INT64_MAX;
}

void btsig_test_init_descriptor(btsig_characteristic_descriptor* descriptor, btsig_field_row* fields,
                                uint16_t field_count, uint16_t value_size) {
    *descriptor = (btsig_characteristic_descriptor){0};
    descriptor->tables.fields = fields;
    descriptor->layout.field_count = field_count;
    descriptor->layout.size = value_size;
}

void btsig_test_assert_error(btsig_error error, btsig_status status) {
    assert_int_equal(error.status, status);
}
