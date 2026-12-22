#ifndef BTSIG_TYPES_SCALAR_H
#define BTSIG_TYPES_SCALAR_H

#include "btsig/types/status.h"
#include "btsig/types/uint128.h"

// One scalar whose format follows an attached characteristic.
typedef struct btsig_scalar_value {
    btsig_value_kind kind;
    union {
        uint8_t unsigned8;
        int8_t signed8;
        uint16_t unsigned16;
        int16_t signed16;
        uint32_t unsigned32;
        int32_t signed32;
        uint64_t unsigned64;
        double real;
        btsig_uint128 unsigned128;
    } as;
} btsig_scalar_value;

#endif
