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

## Linux advertising scanner

`advertising_scan/` uses BlueZ to scan a real Bluetooth controller, feeds each
advertising structure through the C11 parsing API, and decodes supported schemas.
The Bluetooth stack remains outside `btsig/`.

```bash
cmake -S examples/advertising_scan -B .tmp/btsig-scan-build -G Ninja
cmake --build .tmp/btsig-scan-build
.tmp/btsig-scan-build/advertising_scan 10
```

The scanner requires a Linux Bluetooth controller and permission to manage HCI
scanning. Use `--payload HEX` to exercise parsing without opening a controller.
The C11 library decodes supported AD values; the example only formats the typed
result. UUID lists and Service Data are decoded for 16-bit, 32-bit, and 128-bit
UUIDs.

```bash
.tmp/btsig-scan-build/advertising_scan --payload 05030D18180D05160D18AABB
```

## Archived Python examples

The remaining `*.py` examples target the former Python package now under
`archived/python-lib/`. They are not the supported library API. Prefer the C sample above
until a Python binding exists (deferred per ADR-015).
