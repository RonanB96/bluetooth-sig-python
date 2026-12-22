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

On `BTSIG_OK`, `value` is populated. A single-field sentinel such as Temperature not-known returns
that status and leaves `value` unchanged.

A compound sentinel still stores each field schema value, including a declared special such as
Date of Birth year `0`, and then returns the status. The error can contain a field name and the
relevant consumed spans.

## Encode

```c
size_t written = 0;
btsig_error error = btsig_encode_temperature(
    BTSIG_OK,
    &value,
    output,
    output_size,
    &written);
```

Pass `BTSIG_OK` to encode the typed measurement. Pass a sentinel status that the schema declares,
such as `BTSIG_NOT_KNOWN` or `BTSIG_OR_GREATER`, to write that sentinel.

`value` may be `NULL` only when that status is declared and every field declares the same meaning.
A mixed compound keeps known members and puts the schema special in each unknown field, for
example Date of Birth year `0` with day `15`.

A status the schema does not declare fails. Discard the output on failure. `written` is meaningful
only after success.

## Descriptor API

Generated functions call `btsig_codec_decode` and `btsig_codec_encode`. Use the descriptor API only
when code must operate generically; the generated functions provide the type-checked boundary.

## UUID dispatch

Characteristic assigned UUIDs are read by the generator and emitted into descriptors. The public
C API does not currently provide a UUID-to-codec lookup or a generic decode-by-UUID entry point.
Consumers must select the generated API by their application contract.
