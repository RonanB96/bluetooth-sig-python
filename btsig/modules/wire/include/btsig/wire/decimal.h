#ifndef BTSIG_WIRE_DECIMAL_H
#define BTSIG_WIRE_DECIMAL_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// 10 raised to `exponent`, by repeated multiplication.
double btsig_wire_decade(uint32_t exponent);

#ifdef __cplusplus
}
#endif

#endif
