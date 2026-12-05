#include "btsig/wire/decimal.h"

static const double decimal_radix = 10.0;

double btsig_wire_decade(uint32_t exponent) {
    double decade = 1.0;
    for (uint32_t step = 0; step < exponent; ++step) {
        decade *= decimal_radix;
    }
    return decade;
}
