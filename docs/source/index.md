# Bluetooth SIG Schema Library

C11 library for Bluetooth SIG characteristic serialisation and deserialisation, with generated
codecs from official SIG YAML. Full characteristic and service schema coverage is the baseline
requirement.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Welcome

The supported library lives under `btsig/`. Build-time tooling under `tools/gss_ir/` turns SIG
YAML into C tables. Callers decode and encode characteristic values through typed C entry points.
A Python binding and other former extras are deferred until the coverage baseline is met. The
former Python package is under `archived/python-lib/`.

## Key Features

- **Standards-based** — Official Bluetooth SIG YAML submodule as the build-time source
- **C11 ABI** — Typed structs, `btsig_error`, libm for real and scaled values
- **Generated codecs** — Thin wrappers over one descriptor-driven codec
- **Overrides** — Handwritten codecs where the shared descriptor cannot express a layout
- **Coverage baseline** — Every characteristic and every service schema (see ADR-015)

## Quick Example

Build and run the C sample:

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
```

See `examples/characteristic_api/c/main.c` for decode and encode calls.

## Getting Started

| I want to... | Read this |
| --- | --- |
| Understand the product boundary | [Design Decisions](explanation/architecture/decisions.md) |
| See the architecture | [Architecture Overview](explanation/architecture/overview.md) |
| Choose the C entry points | [API Overview](explanation/api-overview.md) |
| Know what is out of scope | [Limitations](explanation/limitations.md) |

Tutorials and how-to pages may still describe `archived/python-lib/`. Prefer the Explanation
section until those pages are rewritten.

## Support

- **Issues**: [GitHub Issues](https://github.com/ronanb96/bluetooth-sig-python/issues)
- **Source Code**: [GitHub Repository](https://github.com/ronanb96/bluetooth-sig-python)
- **Integration branch**: `v2_dev`

## License

This project is licensed under the MIT License — see the
[LICENSE](https://github.com/RonanB96/bluetooth-sig-python/blob/main/LICENSE) file for details.

```{toctree}
:maxdepth: 2
:hidden:

tutorials/index
how-to/index
api/index
explanation/index
community/index
performance/index
```
