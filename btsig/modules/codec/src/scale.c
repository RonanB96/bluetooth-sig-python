#include <math.h>

#include "internal.h"

static const double decimal_radix = 10.0;
static const double binary_radix = 2.0;

static double apply_decimal(double value, int8_t exponent) {
    double decade = 1.0;
    if (exponent >= 0) {
        for (int8_t step = 0; step < exponent; ++step) {
            decade *= decimal_radix;
        }
        return value * decade;
    }
    for (int8_t step = exponent; step < 0; ++step) {
        decade *= decimal_radix;
    }
    return value / decade;
}

static double apply_binary(double value, int8_t exponent) {
    if (exponent >= 0) {
        for (int8_t step = 0; step < exponent; ++step) {
            value *= binary_radix;
        }
        return value;
    }
    for (int8_t step = exponent; step < 0; ++step) {
        value /= binary_radix;
    }
    return value;
}

double codec_scale_raw(int64_t raw, const btsig_field_descriptor* field) {
    const btsig_scale_spec* scale = &field->scale;
    const double coefficient = (double)scale->coefficient;
    return apply_binary(apply_decimal((double)raw * coefficient, scale->decimal_exponent), scale->binary_exponent);
}

static double scale_factor(const btsig_field_descriptor* field) {
    const btsig_scale_spec* scale = &field->scale;
    return apply_binary(apply_decimal((double)scale->coefficient, scale->decimal_exponent), scale->binary_exponent);
}

btsig_error codec_raw_from_scaled(double member, const btsig_field_descriptor* field, int64_t* raw) {
    if (!isfinite(member)) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    const double factor = scale_factor(field);
    if (!isfinite(factor) || factor == 0.0) {
        return codec_make_error(BTSIG_INVALID_ARGUMENT, NULL, (btsig_bytes){0});
    }
    const double quotient = member / factor;
    const double highest = (double)INT64_MAX;
    const double lowest = (double)INT64_MIN;
    if (!isfinite(quotient) || quotient >= highest || quotient < lowest) {
        return codec_make_error(BTSIG_OUT_OF_RANGE, NULL, (btsig_bytes){0});
    }
    // llround rounds halfway cases away from zero (C11 7.12.9.7).
    *raw = (int64_t)llround(quotient);
    return codec_make_error(BTSIG_OK, NULL, (btsig_bytes){0});
}
