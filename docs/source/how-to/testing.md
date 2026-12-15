# Test the library and generator

The repository tests two production boundaries:

1. Python unit, integration and system tests for `tools/gss_ir/`;
2. C unit, integration and system tests for the observable `btsig` runtime.

## Python tooling tests

```bash
python -m pytest tests/unit/ -q
python -m pytest tests/integration/ -q
python -m pytest tests/system/ -q
```

Or run the active Python suite:

```bash
python -m pytest tests/ -q
```

Normaliser tests use focused local inputs. Integration tests read the SIG corpus or compile C
probes. System tests enforce repository-wide generation and policy contracts.

## C runtime tests

Install cmocka development files, then configure the standalone test project:

```bash
cmake -S tests/c -B .tmp/btsig-c-tests -G Ninja
cmake --build .tmp/btsig-c-tests
```

Run all C tests or select a level:

```bash
ctest --test-dir .tmp/btsig-c-tests --output-on-failure
ctest --test-dir .tmp/btsig-c-tests -L unit --output-on-failure
ctest --test-dir .tmp/btsig-c-tests -L integration --output-on-failure
ctest --test-dir .tmp/btsig-c-tests -L system --output-on-failure
```

The system label links the complete `btsig::btsig` target and checks public headers, generated
codecs, UUIDs and Advertising Data.

## Sanitised C tests

```bash
cmake -S tests/c -B .tmp/btsig-c-tests-sanitize -G Ninja -DBTSIG_TEST_SANITIZERS=ON
cmake --build .tmp/btsig-c-tests-sanitize
ctest --test-dir .tmp/btsig-c-tests-sanitize --output-on-failure
```

## Regeneration checks

After changing the generator or emitter, run:

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
git diff -- generated btsig/generated
```

`generated/` and `btsig/generated/` are generated outputs and must match regeneration. A
second run should be deterministic.

## Formatting and static checks

```bash
./scripts/format.sh --check
./scripts/lint.sh --all
```

For the C workflow used in CI, see `.github/workflows/btsig.yml`.
