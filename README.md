# Bluetooth SIG Schema Library

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

C11 library for serialising and deserialising Bluetooth SIG characteristic values. A
generated characteristic header exposes a typed C value and matching decode/encode functions.
Advertising Data payloads use the same descriptor-driven codec, with separate iterator, parser
and builder APIs.

The build-time generator reads the read-only Bluetooth SIG YAML submodule. The runtime C library
does not parse YAML and does not contain a BLE stack.

**Migration branch:** `v2_dev`. The repository still prohibits merging that migration into `main`
without an explicit confirmation from the maintainer.

## Current status

| Area | State |
| --- | --- |
| Characteristic codecs | Partial; the generated coverage reference records supported and blocked identifiers |
| Advertising payload codecs | Partial; the generated coverage reference records the assigned types covered |
| Advertising APIs | Implemented: LTV iterator, parsed payload, and allocation-free builder |
| Assigned-number names | Implemented for company identifiers, service UUIDs and Appearance values |
| Service membership schemas | Generated service UUID rows, permitted-characteristic tables, and a membership helper |
| Public characteristic UUID dispatch | Generated lookup from a 16-bit or SIG-base 128-bit UUID to the characteristic descriptor |
| GATT descriptor codecs | Generated typed codecs and UUID lookup for retained descriptor layouts |
| Former Python package | Archived under `archived/python-lib/` |

Current counts are generated from
[`generated/classification.json`](generated/classification.json) after generation. See the
[coverage reference](docs/source/reference/characteristics.md) for blocker classes and identifiers.

## Repository layout

```text
bluetooth_sig/   read-only SIG YAML submodule
tools/gss_ir/    Python build-time normaliser, IR and C emitter
generated/       canonical IR, manifest, classification and errors
btsig/           C11 runtime, generated codecs and generated assigned-number tables
examples/        C characteristic and advertising examples
```

## Start here

- Consumers: [build the library and run the sample](docs/source/tutorials/installation.md)
- C API users: [decode and encode a characteristic](docs/source/how-to/characteristics.md)
- Advertising integrations: [parse and build Advertising Data](docs/source/how-to/advertising-parsing.md)
- Contributors: [contribution workflow](CONTRIBUTING.md)
- Maintainers: [architecture records](docs/source/explanation/architecture/decisions.md)

Applications link `btsig::btsig`. The library has no connection, discovery or controller API.

## Documentation

The [documentation index](docs/source/index.md) routes readers by task and detail level.
- [Architecture decisions](docs/source/explanation/architecture/decisions.md)
- [Current execution plan](.tmp/plan.md)

## Licence

MIT
