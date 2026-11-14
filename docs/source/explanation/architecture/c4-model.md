# C4 Architecture Model

## Context

In: characteristic bytes. Out: a filled C struct and `btsig_error`.
Out of scope: BLE stack, ATT, L2CAP, HCI, adapters, advertising PDUs.

## Containers

| Container | Role |
|---|---|
| `btsig/` | C11 codec, libm |
| `tools/gss_ir/` | YAML → IR → C |
| `bluetooth_sig/` | Read-only SIG YAML |
| `examples/characteristic_api/` | C sample |

## Components

`btsig::btsig` contains the layers characteristics → codec → wire and schema → types as source directories.

Field rows hold no pointers. Headers: `btsig/modules/*/include/btsig/` and `btsig/generated/<name>/include/btsig/`.
