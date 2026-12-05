# Examples

## Supported C sample

`characteristic_api/` builds against `btsig::characteristics` (C11).

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
```

See `characteristic_api/c/main.c` and `btsig/README.md`.

## Archived Python examples

The remaining `*.py` examples target the former Python package now under
`archived/python-lib/`. They are not the supported library API. Prefer the C sample above
until a Python binding exists (deferred per ADR-015).
