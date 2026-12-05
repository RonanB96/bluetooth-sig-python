#ifndef BTSIG_TYPES_UINT128_H
#define BTSIG_TYPES_UINT128_H

#include <stdint.h>

// Core Section 2.9 stores a 128-bit unsigned integer in 16 octets, least significant octet first.
enum { BTSIG_UINT128_OCTETS = 16 };

typedef uint8_t btsig_uint128[BTSIG_UINT128_OCTETS];

#endif
