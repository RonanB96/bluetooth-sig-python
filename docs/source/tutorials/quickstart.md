# Decode and encode a characteristic

This tutorial follows the maintained
[`examples/characteristic_api/c/main.c`](https://github.com/RonanB96/bluetooth-sig-python/blob/main/examples/characteristic_api/c/main.c)
sample. The sample is the source of truth for working decode/encode code and is exercised by the
repository build.

Build the library first by following [Installation](installation.md).

## 1. Run the example

```bash
.tmp/btsig-sample-build/characteristic_api_c
```

The final line is `sample ok`.

## 2. Follow the Battery Level path

Open `examples/characteristic_api/c/main.c` and find `battery_level()`. It demonstrates the
complete workflow:

1. Construct `btsig_bytes` from the received characteristic value.
2. Call `btsig_decode_battery_level`.
3. Read the generated `btsig_battery_level` value.
4. Call `btsig_encode_battery_level`.
5. Check `written`, the encoded bytes and the returned `btsig_error`.

After generation, inspect the local `btsig/generated/battery_level/include/btsig/battery_level.h`
header for the generated type and function declarations.

## 3. Compare the other examples

The same source file then exercises:

- scaled Temperature values;
- a recognised Temperature sentinel;
- a compound Temperature Range;
- a multi-field Electric Current Specification.

These cases show how generated value types differ while the decode/encode call pattern stays the
same.

## 4. Integrate the pattern

Use the sample as a template and replace:

- the generated header;
- the generated value type;
- the generated decode and encode function names;
- the caller-owned wire and output buffers.

Keep the same error checks. Link the consuming target to `btsig::btsig`.

For exact signatures and statuses, use the [C API reference](../api/index.md). For task-specific
usage notes, continue to [Decode and encode characteristics](../how-to/characteristics.md).
