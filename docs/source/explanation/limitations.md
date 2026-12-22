# Current limitations

## Runtime boundary

- No BLE transport, controller, adapter, HCI, ATT, L2CAP, connection or discovery API.
- No GATT server role.
- No runtime YAML parsing.
- On non-Windows builds, the wire and codec libraries link libm.
- Generated values do not retain a parallel raw member.

## Coverage

- Characteristic coverage is partial. Supported documents and blocked identifiers are derived from
  `generated/classification.json` and `generated/errors.json`.
- Advertising Data payload coverage is partial. The coverage reference lists generated assigned
  types.
- GATT service UUID rows and permitted-characteristic membership tables are generated.
  The membership helper accepts a service UUID and characteristic UUID only when those
  tables permit the pair.
- Characteristic UUID dispatch covers generated codecs only. An assigned UUID without a generated
  codec returns `BTSIG_UNKNOWN_UUID`.

Run the generator before relying on numeric totals in a branch that may have changed the corpus.
The generated [coverage reference](../reference/characteristics.md) is the current derived view.

## Validation policy

RFU bit transmission rules and UTF-8 content validation remain deferred. See the
[codec conflict register](architecture/codec-conflicts.md) for the exact current behaviour and
resolution evidence required.

## API maturity

The current source exposes C headers and a static CMake target. The repository has not yet
established an installed release package or a cross-release ABI promise.
