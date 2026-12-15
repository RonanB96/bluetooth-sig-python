# Decode and encode characteristics

Use the generated header for a selected characteristic. Exact function signatures and the shared
status table are in the [C API reference](../api/index.md).

## Select a header

Generated characteristic directory and header names are the final component of the SIG
identifier, converted to C form. For example:

```c
#include "btsig/temperature.h"
#include "btsig/temperature_range.h"
#include "btsig/rsc_measurement.h"
```

Check [current coverage](../reference/characteristics.md) before relying on a characteristic.
An unsupported identifier appears in `generated/errors.json`.

## Decode

```c
btsig_temperature value = {0};
btsig_error error = btsig_decode_temperature(
    (btsig_bytes){wire, wire_size},
    NULL,
    &value);
```

On `BTSIG_OK`, `value` is populated. On another status, do not use fields that decode did not
populate. The error can contain a field name and the relevant consumed spans.

## Encode

```c
size_t written = 0;
btsig_error error = btsig_encode_temperature(
    &value,
    output,
    output_size,
    &written);
```

Discard the output on failure. `written` is meaningful only after success.

## Descriptor API

Generated functions call `btsig_codec_decode` and `btsig_codec_encode`. Use the descriptor API only
when code must operate generically; the generated functions provide the type-checked boundary.

## UUID dispatch

Characteristic assigned UUIDs are read by the generator and emitted into descriptors. The public
C API does not currently provide a UUID-to-codec lookup or a generic decode-by-UUID entry point.
Consumers must select the generated API by their application contract.
