#include "btsig/wire/bitfield.h"

#include <math.h>

#include "medfloat_internal.h"

static btsig_error decode(int64_t raw, const DecimalFloat* format, double* out) {
    if (raw == format->positive_infinity) {
        *out = INFINITY;
        return btsig_error_from_status(BTSIG_OK);
    }
    if (raw == format->negative_infinity) {
        *out = -INFINITY;
        return btsig_error_from_status(BTSIG_OK);
    }
    if (raw == format->nan) {
        *out = NAN;
        return btsig_error_from_status(BTSIG_OK);
    }
    if (raw == format->nres || raw == format->reserved) {
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }
    const uint64_t bits = (uint64_t)raw;
    const int32_t mantissa =
        (int32_t)btsig_wire_sign_extend(btsig_wire_extract(bits, 0, format->mantissa_bits), format->mantissa_bits);
    const int32_t exponent = (int32_t)btsig_wire_sign_extend(
        btsig_wire_extract(bits, format->mantissa_bits, format->exponent_bits), format->exponent_bits);
    const double value = medfloat_product(mantissa, exponent);
    if (!isfinite(value)) {
        return btsig_error_from_status(BTSIG_OUT_OF_RANGE);
    }
    *out = value;
    return btsig_error_from_status(BTSIG_OK);
}

btsig_error btsig_wire_decode_medfloat16(int64_t raw, double* value) {
    if (value == NULL) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    return decode(raw, &btsig_medfloat16_format, value);
}

btsig_error btsig_wire_decode_medfloat32(int64_t raw, double* value) {
    if (value == NULL) {
        return btsig_error_from_status(BTSIG_INVALID_ARGUMENT);
    }
    return decode(raw, &btsig_medfloat32_format, value);
}
