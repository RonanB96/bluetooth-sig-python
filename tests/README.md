# Test suite

The active suite covers the C11 `btsig` library and its build-time Python tools. Tests
are split by the production boundary they exercise:

```text
tests/
├── unit/
│   ├── support/            # Shared synthetic files, models, and fakes
│   └── tools/gss_ir/       # One test file per Python production module
├── integration/
│   ├── tools/gss_ir/       # Generator, emitter, and SIG corpus contracts
│   └── btsig/modules/      # C probes against the matching runtime module
└── system/
    └── tools/gss_ir/       # Repository-wide structural and policy checks
```

## Unit tests

Run isolated Python-tool behaviour with:

```bash
python -m pytest tests/unit/ -q
```

Unit tests mock neighbouring interfaces when they exercise orchestration. Parser and
normaliser tests use local values instead of the SIG submodule or generated output.
Repository files and cross-module readers are represented by fakes from `tests/unit/support/`.

## Integration tests

Integration tests exercise the GSS IR generator and emitter with generated C and the
`btsig` modules:

```bash
python -m pytest tests/integration/ -q
```

## System tests

System tests enforce repository-wide contracts:

```bash
python -m pytest tests/system/ -q
```

## Complete active suite

```bash
python -m pytest tests/ -q
```

Choose the level from the boundary exercised by the test, not from its size or number
of assertions. Tests for the former Python runtime are retained outside pytest
discovery under `archived/python-lib/tests/`.

## C11 tests

C runtime tests use cmocka, CMake, and CTest. Install the system development package
`libcmocka-dev`, then configure the standalone test project:

```bash
cmake -S tests/c -B .tmp/btsig-c-tests -G Ninja
cmake --build .tmp/btsig-c-tests
ctest --test-dir .tmp/btsig-c-tests -N
```

Run the levels independently with their labels:

```bash
ctest --test-dir .tmp/btsig-c-tests -L unit --output-on-failure
ctest --test-dir .tmp/btsig-c-tests -L integration --output-on-failure
ctest --test-dir .tmp/btsig-c-tests -L system --output-on-failure
```

Unit executables own one handwritten runtime translation unit and use C fixtures at
its dependency boundaries. The integration executables compile real cooperating
codec and wire modules, including selected generated descriptors. The `system`
label links the complete `btsig::btsig` library and checks public headers, generated
decode/encode workflows, failure preservation, and public status values. Generated C,
SIG YAML, and C `.c` inclusion are excluded from test implementation.

Run the source manifest and optional ASan/UBSan build with:

```bash
cmake --build .tmp/btsig-c-tests --target btsig_c_source_test_manifest
cmake -S tests/c -B .tmp/btsig-c-tests-sanitize -G Ninja -DBTSIG_TEST_SANITIZERS=ON
cmake --build .tmp/btsig-c-tests-sanitize
ctest --test-dir .tmp/btsig-c-tests-sanitize --output-on-failure
```

CTest and pytest are separate entry points. Keep Python tests for the generator and
use CTest for observable runtime C behaviour.
