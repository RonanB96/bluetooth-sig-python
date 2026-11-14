#ifndef BTSIG_WIRE_MEDFLOAT_INTERNAL_H
#define BTSIG_WIRE_MEDFLOAT_INTERNAL_H

#include "medfloat.h"

typedef struct Int32Range {
    int32_t minimum;
    int32_t maximum;
} Int32Range;

// Exponent then mantissa, base 10. Specials are exact words, not products.
typedef struct DecimalFloat {
    uint8_t exponent_bits;
    uint8_t mantissa_bits;
    Int32Range exponent;
    Int32Range mantissa;
    int64_t positive_infinity;
    int64_t negative_infinity;
    int64_t nan;
    int64_t nres;
    int64_t reserved;
} DecimalFloat;

extern const DecimalFloat btsig_medfloat16_format;
extern const DecimalFloat btsig_medfloat32_format;

// 10^exponent. A negative exponent is the reciprocal of the positive power.
double medfloat_decade_power(int32_t exponent);
// mantissa * 10^exponent.
double medfloat_product(int32_t mantissa, int32_t exponent);

#endif
