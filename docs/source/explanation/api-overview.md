# API Overview

C API under `btsig/`. Named decode/encode is present. Lookup by assigned UUID is not.

| Call | Result |
|---|---|
| `btsig_decode_<name>(input, context, value)` | `btsig_error`, fills `value` |
| `btsig_encode_<name>(value, context, output, written)` | `btsig_error`, fills `output` |
| `btsig_codec_decode` / `btsig_codec_encode` | same, for a descriptor |

Headers: `btsig/generated/<name>/include/btsig/`, `btsig/modules/codec/include/btsig/codec/`. Link `btsig::characteristics`.

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
```

Service UUID tables are not generated yet (`.tmp/plan.md` stories C–D).
