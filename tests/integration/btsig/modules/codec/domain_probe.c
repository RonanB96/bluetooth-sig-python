// Prints the raw domain the codec assumes for a row that stores no range: type, slice width, minimum, maximum.
#include <inttypes.h>
#include <stdio.h>

#include "internal.h"

// Octets each BTSIG_CONCERN_DATA_* macro writes, in btsig_concern bit order.
#define MACRO_OCTETS(...) sizeof((const uint8_t[]){__VA_ARGS__})

int main(void) {
    const size_t macro_octets[BTSIG_CONCERN_COUNT] = {
        MACRO_OCTETS(BTSIG_CONCERN_DATA_RANGE(0, 0)),     MACRO_OCTETS(BTSIG_CONCERN_DATA_FLAGS_MASK(0)),
        MACRO_OCTETS(BTSIG_CONCERN_DATA_SCALE(1, 0, 0)),  MACRO_OCTETS(BTSIG_CONCERN_DATA_UNIT(0)),
        MACRO_OCTETS(BTSIG_CONCERN_DATA_SENTINELS(0, 0)), MACRO_OCTETS(BTSIG_CONCERN_DATA_ALLOWED(0, 0)),
        MACRO_OCTETS(BTSIG_CONCERN_DATA_UTF8(0)),         MACRO_OCTETS(BTSIG_CONCERN_DATA_SLICE(0, 1)),
        MACRO_OCTETS(BTSIG_CONCERN_DATA_ARRAY(1, 16, 1)), MACRO_OCTETS(BTSIG_CONCERN_DATA_PRESENCE_CODES(0)),
    };
    for (size_t bit = 0; bit < BTSIG_CONCERN_COUNT; ++bit) {
        printf("concern %zu %zu %zu\n", bit, macro_octets[bit], codec_concern_octets(bit));
    }
    static const uint8_t widths[] = {0, 1, 3, 8, 15, 32, 64};
    for (uint8_t type = 0; type <= BTSIG_WIRE_GATT_UUID; ++type) {
        for (size_t index = 0; index < sizeof widths; ++index) {
            // A slice is only meaningful on a plain unsigned word.
            if (widths[index] != 0 && type > BTSIG_WIRE_UINT64) {
                continue;
            }
            int64_t minimum = 0;
            int64_t maximum = 0;
            if (codec_wire_domain(type, widths[index], &minimum, &maximum)) {
                printf("%u %u %" PRId64 " %" PRId64 "\n", type, widths[index], minimum, maximum);
            }
        }
    }
    return 0;
}
