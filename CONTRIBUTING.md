# Contributing

The supported library is the C11 schema codec under `btsig/`. Python is build-time tooling under
`tools/gss_ir/`. The former Python runtime is retained under `archived/python-lib/` for reference.

## Ways to contribute

- Report bugs with reproduction input, expected/observed status and compiler/toolchain versions.
- Extend the normaliser or emitter for a documented unsupported grammar.
- Add tests for a generator or codec behaviour change.
- Improve C11 consumer, architecture or maintainer documentation.
- File focused issues for entries in `generated/errors.json`.

## Set up and verify

1. Complete the [build tutorial](docs/source/tutorials/installation.md).
2. Install the contributor tools with `python -m pip install --group dev` and run
   `pre-commit install`.
3. Follow the [testing guide](docs/source/how-to/testing.md) for the changed production boundary.
4. Run `./scripts/lint.sh --all` for Python tooling changes.

The C test project also requires cmocka. On Debian/Ubuntu, the package is `libcmocka-dev`.

## Pull request rules

1. Use narrowly scoped commits and tests for the changed production boundary.
2. Do not edit `generated/` or `btsig/generated/` by hand.
3. Record the authoritative YAML/specification text before changing Bluetooth semantics.
4. Update public or architecture documentation when a contract changes.
5. Keep the C runtime independent of BLE stack and connection APIs.

The `v2_dev` integration policy is recorded in the [architecture decisions](docs/source/explanation/architecture/decisions.md).
Any change to that policy requires maintainer confirmation.

## Code of conduct

This project uses the [Contributor Code of Conduct](CODE_OF_CONDUCT.md).
