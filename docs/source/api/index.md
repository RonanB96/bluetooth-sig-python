# C API Reference

The public API is C11. The main integration target is `btsig::btsig`.

## Public headers

| Header | Purpose |
| --- | --- |
| `btsig/<characteristic>.h` | Generated typed value plus decode/encode |
| `btsig/ad/<ad_type>.h` | Generated typed AD payload plus decode/encode |
| `btsig/codec/codec.h` | Descriptor-level decode/encode |
| `btsig/advertising/advertising.h` | LTV iterator and payload decode |
| `btsig/advertising/parsed.h` | Bounded parsed advertisement |
| `btsig/advertising/builder.h` | Allocation-free AD builder |
| `btsig/assigned_numbers/assigned_numbers.h` | Company, service and Appearance names |
| `btsig/service_membership/service_membership.h` | Service UUID membership helper |
| `btsig/characteristic_uuids/characteristic_uuids.h` | Characteristic UUID to descriptor lookup |
| `btsig/descriptors/descriptors.h` | GATT descriptor UUID to codec lookup |
| `btsig/types/status.h` | Byte spans, context, errors and statuses |
| `btsig/types/uuid.h` | 16/32/128-bit Bluetooth UUID values |

Generated headers are created by `python -m tools.gss_ir.emit_cpp
tools/gss_ir/characteristics.json`.

## Characteristic functions

```c
btsig_error btsig_decode_<name>(
    btsig_bytes input,
    const btsig_context *context,
    btsig_<name> *value);

btsig_error btsig_encode_<name>(
    const btsig_<name> *value,
    uint8_t *output,
    size_t output_size,
    size_t *written);

btsig_error btsig_encode_sentinel_<name>(
    btsig_status status,
    uint8_t *output,
    size_t output_size,
    size_t *written);

btsig_error btsig_encode_sentinel_<name>(
    btsig_status status,
    const btsig_<name> *value,
    uint8_t *output,
    size_t output_size,
    size_t *written);

btsig_error btsig_codec_encode(
    const btsig_characteristic_descriptor *descriptor,
    const void *value,
    size_t value_size,
    uint8_t *output,
    size_t output_size,
    size_t *written);

btsig_error btsig_codec_encode_sentinel(
    const btsig_characteristic_descriptor *descriptor,
    btsig_status status,
    const void *value,
    size_t value_size,
    uint8_t *output,
    size_t output_size,
    size_t *written);

btsig_error btsig_encode_gatt_descriptor(
    const btsig_uuid *uuid,
    const void *value,
    size_t value_size,
    const btsig_context *context,
    uint8_t *output,
    size_t output_size,
    size_t *written);

btsig_error btsig_encode_gatt_descriptor_sentinel(
    const btsig_uuid *uuid,
    btsig_status status,
    const void *value,
    size_t value_size,
    const btsig_context *context,
    uint8_t *output,
    size_t output_size,
    size_t *written);
```

A schema that declares a sentinel also emits `btsig_encode_sentinel_<name>`. When every encoded
field can carry that sentinel, the function takes the status and the output buffer. When a field
stays a measurement, the function also takes the typed value.

Generated decode functions document their output and return a `btsig_error`. Decode of a
single-field declared sentinel returns the matching status and does not store that sentinel as a
measurement. Compound decode stores each field schema value, including a declared special, and
still returns the sentinel status. Normal encode writes the typed value. Sentinel encode writes a
sentinel status declared by that schema.
Encode functions warn that output can be incomplete on failure and must be discarded. `context` is
reserved and may be `NULL`.

## Common statuses

| Status | Meaning |
| --- | --- |
| `BTSIG_OK` | Operation completed |
| `BTSIG_INSUFFICIENT_DATA` | Input ended before the schema or present field |
| `BTSIG_LENGTH_MISMATCH` | Input has trailing octets for the selected schema |
| `BTSIG_UNKNOWN_UUID` | UUID is not a generated characteristic or GATT descriptor codec |
| `BTSIG_OUT_OF_RANGE` | Wire or value is outside the represented domain |
| `BTSIG_BUFFER_TOO_SMALL` | Output or caller storage is too small |
| `BTSIG_INVALID_ARGUMENT` | One or more API arguments are invalid |
| `BTSIG_NOT_KNOWN` | The wire value is a recognised not-known sentinel |
| `BTSIG_NOT_VALID` | The wire value is a recognised not-valid sentinel |
| `BTSIG_NOT_CONFIGURED` | The wire value is a recognised not-configured sentinel |
| `BTSIG_UNKNOWN_AD_TYPE` | No generated AD payload decoder exists |
| `BTSIG_OR_GREATER` | The wire value is a recognised or-greater sentinel |
| `BTSIG_NOT_AVAILABLE` | The wire value is a recognised not-available sentinel |

## Stability

Generated characteristic APIs are derived from the canonical IR and follow the C value contract in
ADR-013. Schema version 1 is emitted by the current toolchain. The project has not yet established
an installed-package ABI or public versioning policy for release archives.
