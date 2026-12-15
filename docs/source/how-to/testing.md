# Test the library and generator

The repository tests two production boundaries:

1. Python unit, integration and system tests for `tools/gss_ir/`;
2. C unit, integration and system tests for the observable `btsig` runtime.

## Python tooling tests

Complete the [build tutorial](../tutorials/installation.md) first. The tests also need the `dev`
dependency group and a C compiler available as `cc`.

```bash
python -m pip install --group dev
```

Then run a level:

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

After changing the generator or emitter, regenerate both trees and rerun the tests:

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
python -m pytest tests/ -q
```

`generated/` and `btsig/generated/` are ignored by Git, so `git diff` does not show their
changes. `test_regeneration_is_deterministic` checks that two runs produce identical output.

## Formatting and static checks

`lint.sh --all` also requires ShellCheck.

```bash
./scripts/format.sh --check
./scripts/lint.sh --all
```

For the C workflow used in CI, see `.github/workflows/btsig.yml`.
