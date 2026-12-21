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
    &value,
    output,
    output_size,
    &written);
```

Normal encode writes the typed measurement. A schema that declares a sentinel also provides
`btsig_encode_sentinel_<name>`. Pass a declared status such as `BTSIG_NOT_KNOWN` or
`BTSIG_OR_GREATER` to write that sentinel. Temperature sentinel encode does not take a value.
A compound schema whose other fields stay measurements takes the typed value as well. A mixed
compound keeps known members and puts the schema special in each unknown field, for example Date
of Birth year `0` with day `15`. A status the schema does not declare fails with
`BTSIG_INVALID_ARGUMENT`.
Discard the output on failure. `written` is meaningful only after success.

## Descriptor API

Generated functions call `btsig_codec_decode`, `btsig_codec_encode`, and, when the schema declares
a sentinel, `btsig_codec_encode_sentinel`. Use the descriptor API only when code must operate
generically; the generated functions provide the type-checked boundary.

## UUID dispatch

```c
const btsig_characteristic_descriptor* descriptor = NULL;
btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = 0x2A6E}};
btsig_error error = btsig_characteristic_descriptor_by_uuid(&uuid, &descriptor);
```

The lookup accepts an assigned 16-bit UUID and its SIG-base 128-bit form. The returned descriptor
is the same object the named decode and encode functions use. An unknown or non-SIG UUID returns
`BTSIG_UNKNOWN_UUID`. Named decode and encode functions stay available.
