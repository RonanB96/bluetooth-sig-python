#include "btsig/wire/decimal.h"

#include "medfloat_internal.h"

// ISO/IEEE 11073-20601 SFLOAT-Type, Personal Health Devices Transcoding White Paper V15r00 §2.2.2.
const DecimalFloat btsig_medfloat16_format = {
    .exponent_bits = 4,
    .mantissa_bits = 12,
    .exponent = {.minimum = -8, .maximum = 7},
    .mantissa = {.minimum = -2048, .maximum = 2047},
    .positive_infinity = 0x07FE,
    .negative_infinity = 0x0802,
    .nan = 0x07FF,
    .nres = 0x0800,
    .reserved = 0x0801,
};

// ISO/IEEE 11073-20601 FLOAT-Type, Personal Health Devices Transcoding White Paper V15r00 §2.2.1.
const DecimalFloat btsig_medfloat32_format = {
    .exponent_bits = 8,
    .mantissa_bits = 24,
    .exponent = {.minimum = -128, .maximum = 127},
    .mantissa = {.minimum = -8388608, .maximum = 8388607},
    .positive_infinity = 0x007FFFFE,
    .negative_infinity = 0x00800002,
    .nan = 0x007FFFFF,
    .nres = 0x00800000,
    .reserved = 0x00800001,
};

double medfloat_decade_power(int32_t exponent) {
    if (exponent >= 0) {
        return btsig_wire_decade((uint32_t)exponent);
    }
    // Negating in unsigned arithmetic is defined for INT32_MIN.
    return 1.0 / btsig_wire_decade(0U - (uint32_t)exponent);
}

double medfloat_product(int32_t mantissa, int32_t exponent) {
    return (double)mantissa * medfloat_decade_power(exponent);
}
