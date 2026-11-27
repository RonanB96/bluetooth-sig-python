#include "btsig/battery_level.h"
#include "btsig/imd_status.h"
#include "btsig/object_type.h"
#include "btsig/power.h"
#include "btsig/rsc_measurement.h"

size_t btsig_system_public_type_size(void) {
    return sizeof(btsig_battery_level) + sizeof(btsig_imd_status) + sizeof(btsig_object_type) + sizeof(btsig_power) +
           sizeof(btsig_rsc_measurement) + sizeof(btsig_error);
}
