#include "btsig/wire/bitfield.h"

#include <math.h>
#include <stdbool.h>

#include "medfloat_internal.h"

typedef struct MantissaExponent {
    int32_t mantissa;
    int32_t exponent;
} MantissaExponent;

static bool is_special(int64_t raw, const DecimalFloat* format) {
    return raw == format->positive_infinity || raw == format->negative_infinity || raw == format->nan ||
           raw == format->nres || raw == format->reserved;
}

// The mantissa that stands for `value` at `exponent`, or false when it falls outside the mantissa range.
static bool mantissa_at(double value, int32_t exponent, Int32Range range, int32_t* mantissa) {
    const double potential = value * medfloat_decade_power(-exponent);
    // Bounding the double first keeps llround and the int32_t conversion defined.
    if (!(fabs(potential) <= (double)INT32_MAX)) {
        return false;
    }
    const int32_t rounded = (int32_t)llround(potential);
    if (rounded < range.minimum || rounded > range.maximum) {
        return false;
    }
    *mantissa = rounded;
    return true;
}

static btsig_error choose(double value, Int32Range exponent_range, Int32Range mantissa_range,
                          MantissaExponent* chosen) {
    bool found = false;
    double best_error = INFINITY;
    for (int32_t exponent = exponent_range.minimum; exponent <= exponent_range.maximum; ++exponent) {
        int32_t mantissa = 0;
        if (!mantissa_at(value, exponent, mantissa_range, &mantissa)) {
            continue;
        }
        const double error = fabs(value - medfloat_product(mantissa, exponent));
        if (!found || error < best_error) {
            found = true;
            best_error = error;
            chosen->mantissa = mantissa;
            chosen->exponent = exponent;
            if (error == 0.0) {
                break;
            }
        }
    }
    return btsig_error_from_status(found ? BTSIG_OK : BTSIG_OUT_OF_RANGE);
}

static int64_t pack(MantissaExponent chosen, const DecimalFloat* format) {
    const uint64_t mantissa = btsig_wire_twos_complement(chosen.mantissa, format->mantissa_bits);
    const uint64_t exponent = btsig_wire_twos_complement(chosen.exponent, format->exponent_bits);
    return (int64_t)(mantissa | (exponent << format->mantissa_bits));
}

static btsig_error encode(double value, const DecimalFloat* format, int64_t* out) {
    if (isnan(value)) {
        *out = format->nan;
        return btsig_error_from_status(BTSIG_OK);
    }
    if (isinf(value)) {
        *out = signbit(value) ? format->negative_infinity : format->positive_infinity;
        return btsig_error_from_status(BTSIG_OK);
    }
    MantissaExponent chosen = {0};
    const btsig_error chosen_error = choose(value, format->exponent, format->mantissa, &chosen);
    if (chosen_error.status != BTSIG_OK) {
        return chosen_error;
    }
    const int64_t packed = pack(chosen, format);
    if (is_special(packed, format)) {
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }
    *out = packed;
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_wire_encode_medfloat16(double value, int64_t* raw) {
    if (raw == NULL) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    return encode(value, &btsig_medfloat16_format, raw);
}

btsig_error btsig_wire_encode_medfloat32(double value, int64_t* raw) {
    if (raw == NULL) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    return encode(value, &btsig_medfloat32_format, raw);
}
