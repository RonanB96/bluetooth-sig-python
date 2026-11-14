# Bluetooth SIG Schema Library

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

C11 library for Bluetooth SIG characteristic serialisation and deserialisation, with generated
codecs from official SIG YAML and handwritten overrides where automation cannot express a
layout. Full characteristic and service schema coverage is the baseline requirement.

**Integration branch:** `v2_dev` (do not merge this migration into `main` until coverage work is
done and confirmed).

## Status

| Area | State |
| --- | --- |
| Characteristic C codecs | Partial — generated + overrides under `btsig/`; gaps in `generated/errors.json` |
| Service schemas | Not in `btsig/` yet — planned under ADR-015 |
| Python package | Archived under `archived/python-lib/` |
| Advertising / device APIs | Deferred until the coverage baseline is met |

Living design: `docs/source/explanation/architecture/decisions.md` (ADR-012 to ADR-015).
Active plan: `.tmp/plan.md`.

## Layout

```text
bluetooth_sig/     read-only SIG YAML submodule
tools/gss_ir/      build-time IR normaliser and C emitter
btsig/             C11 types, schema, wire, codec, generated, overrides
examples/          C sample (`characteristic_api`)
archived/          former Python package
```

## Build the C sample

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
```

## Agent guidance

- Project rules: `.github/copilot-instructions.md`
- GATT / generation notes: `.github/instructions/`
- Working directory: repository root

## License

MIT
