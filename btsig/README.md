# `btsig` — C11 SIG schema library

C11 characteristic codec. Service tables are not generated yet (`.tmp/plan.md` stories C–D).

## Layout

```text
modules/
  types/     status and shared C types
  schema/    flash-friendly descriptors
  wire/      words, sub-byte, medfloat, IEEE-754
  codec/     descriptor-driven decode and encode
generated/   emitted characteristic codecs (do not hand-edit)
override/    handwritten codecs; same directory name replaces generated
```

CMake targets: `btsig::types`, `btsig::schema`, `btsig::wire`, `btsig::codec`,
`btsig::characteristics` (`modules/CMakeLists.txt`).

## Regenerate characteristics

From the repository root, with the `bluetooth_sig` submodule present:

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
```

`tools/gss_ir/characteristics.json` is the blacklist (empty = attempt all). Normaliser
failures are listed in `generated/errors.json`.

## Sample

```bash
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
```

## Contract

- Living ADRs: `docs/source/explanation/architecture/decisions.md` (ADR-012 to ADR-015)
- Active coverage plan: `.tmp/plan.md`
- IR contract: `tools/gss_ir/README.md`
