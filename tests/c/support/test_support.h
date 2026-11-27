#ifndef BTSIG_TEST_SUPPORT_H
#define BTSIG_TEST_SUPPORT_H

#include <setjmp.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>

// cmocka uses setjmp and variadic types supplied above.
#include "btsig/schema/descriptor.h"

#include <cmocka.h>

void btsig_test_init_field(btsig_field_descriptor* field, btsig_value_kind kind, uint8_t wire, uint16_t offset);

void btsig_test_init_descriptor(btsig_characteristic_descriptor* descriptor, btsig_field_row* fields,
                                uint16_t field_count, uint16_t value_size);

void btsig_test_assert_error(btsig_error error, btsig_status status);

#endif
