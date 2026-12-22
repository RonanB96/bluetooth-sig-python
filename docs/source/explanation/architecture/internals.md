# Internal architecture

## Codec

The codec loads compact concern data into a working field view for each descriptor row. Runtime
checks include:

- argument and destination/source size validation;
- expected wire length and dynamic optional-field offsets;
- integer, scaled and real conversion;
- range, sentinel and allowed-value checks, including sentinel encode of a declared status from
  the same generated sentinel table that decode uses;
- compound decode that stores later field values after a field sentinel and still returns that
  status;
- UTF-8 or array capacity;
- UUID, UTF-8 and byte-tail copying.

Generated wrappers call the descriptor codec with the exact generated value size. Generated C
contains static assertions for descriptor version, value layout and member offsets.

## Descriptor concerns

Each field row stores only the concerns needed by that field in a compact byte payload. Concern
types include:

- range and flag mask;
- scale and unit;
- sentinels and allowed values;
- UTF-8 capacity and bit slice;
- array bounds and count-prefix mode.

Presence is stored in the row and gates a field on a leading flags word. A gated packed word
and its slices share that gate. A ``gatt_uuid`` field is the remaining 2 or 16 octets and must
be last. The codec walks the wire cursor dynamically.

The build-time source and emission stages are documented in
[Build-time source registries](registry-system.md). The generation commands belong to the
[installation tutorial](../../tutorials/installation.md), not to the runtime internals contract.
