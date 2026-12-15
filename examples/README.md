# Examples

## Characteristic API

`characteristic_api/` links generated C APIs to `btsig::btsig`. Build and run it with the
[installation tutorial](../docs/source/tutorials/installation.md).

The sample demonstrates successful decode/encode, scaling, fixed-size compound values and
sentinel errors. See `characteristic_api/c/main.c`.

## Linux advertising scanner

`advertising_scan/` is a Linux-only BlueZ example. It obtains advertising reports, iterates their
LTV structures and passes each payload to the C11 advertising parser. BlueZ remains outside
`btsig/`.

```bash
cmake -S examples/advertising_scan -B .tmp/btsig-scan-build -G Ninja
cmake --build .tmp/btsig-scan-build
.tmp/btsig-scan-build/advertising_scan 10
```

The scanner requires `bluetooth/hci.h`, the BlueZ Bluetooth library, a Linux Bluetooth controller
and permission to manage HCI scanning. It can parse a payload without a controller:

```bash
.tmp/btsig-scan-build/advertising_scan --payload 05030D18180D05160D18AABB
```

For the scanner's source/API details, use the
[Advertising Data guide](../docs/source/how-to/advertising-parsing.md).

## Python examples

The remaining Python examples target `archived/python-lib/`. They are not examples for the
supported C11 API.
