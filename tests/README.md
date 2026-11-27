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
