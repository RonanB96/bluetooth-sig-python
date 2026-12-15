# Parse and build Advertising Data

The Advertising Data API separates framing from payload decoding:

- `btsig_ad_iter_*` iterates length-type-value structures;
- `btsig_ad_decode_payload` decodes one supported AD type;
- `btsig_ad_parse_payload` produces bounded decoded entries plus raw spans;
- `btsig_ad_builder_*` appends typed or raw structures.

The library operates on reassembled payload bytes. Controller event formats and HCI/transport
handling remain outside `btsig/`.

## Iterate and decode

```c
#include "btsig/ad/tx_power_level.h"
#include "btsig/advertising/advertising.h"

btsig_ad_iterator iterator;
btsig_ad_structure structure;
btsig_tx_power_level power;
bool found = false;

btsig_error error = btsig_ad_iter_init(
    (btsig_bytes){payload, payload_size},
    &iterator);
if (error.status != BTSIG_OK) {
    return 1;
}

while (true) {
    error = btsig_ad_iter_next(&iterator, &structure, &found);
    if (error.status != BTSIG_OK) {
        break;
    }
    if (!found) {
        break;
    }
    if (structure.type == BTSIG_AD_TYPE_TX_POWER_LEVEL) {
        error = btsig_ad_decode_payload(
            structure.type,
            structure.data,
            NULL,
            &power,
            sizeof power);
        if (error.status != BTSIG_OK) {
            break;
        }
    }
}
```

An exhausted payload or a zero terminator returns `BTSIG_OK` with `found == false`. An LTV length
that exceeds the remaining input returns `BTSIG_INSUFFICIENT_DATA`.

## Parse a complete payload

`btsig_ad_parse_payload` writes `btsig_ad_decoded_entry` records into caller storage. Each entry
contains the assigned type, a borrowed raw span and, for supported types, a descriptor and a typed
value in caller scratch.

Unsupported types are retained as raw entries. Typed decoding failure is recorded in that entry's
`error`; parsing can continue. Fatal framing or storage failures preserve the caller's output.

## Build a payload

```c
#include "btsig/advertising/builder.h"

btsig_ad_builder builder;
uint8_t output[31];
size_t written = 0;

if (btsig_ad_builder_init(output, sizeof output, &builder).status != BTSIG_OK ||
    btsig_ad_builder_append_typed(
        &builder,
        BTSIG_AD_TYPE_TX_POWER_LEVEL,
        &power,
        sizeof power).status != BTSIG_OK ||
    btsig_ad_builder_finish(&builder, true, &written).status != BTSIG_OK) {
    return 1;
}
```

Use `btsig_ad_builder_append_raw` for an unsupported or application-owned AD type. Builder,
output and source value spans must not overlap.

## Supported schemas

The [coverage reference](../reference/characteristics.md) lists generated AD types. The Linux
BlueZ scanner in `examples/advertising_scan/` demonstrates real controller input and the
`--payload` mode for controller-free parsing.
