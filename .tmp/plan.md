# Plan: C11 characteristic codec

Contract: `docs/source/explanation/architecture/decisions.md` (ADR-012 to ADR-015).
Do not merge `v2_dev` into `main` until the user confirms.

A known characteristic, or an assigned UUID, goes in with bytes. The codec returns the value the schema defines. Encode is the reverse. An assigned UUID is the 16-bit value or the 128-bit SIG base form of that value. Any other UUID returns `BTSIG_UNKNOWN_UUID`. There is no public UUID lookup yet.

## Rules

- Follow the schema. Do not add a flag, field, or status the schema does not define.
- Generate from SIG YAML. Override only after reporting the unsupported fragment, whether the gap is grammar, normaliser, codec, or override, and the coverage effect, and receiving approval.
- Before a Bluetooth-semantic edit: name the source file, the generator that owns the output, and the command that regenerates it. Otherwise do not edit.
- Contract tests use abstract identifiers. They do not copy a real layout, UUID, unit, or sentinel.
- Do not hand-edit `btsig/generated/` or `generated/`. A generated file must match regeneration.
- Member type is ADR-013. No parallel raw member.
- `codec.c` scales and converts reals. It copies UTF-8 and does not reject an invalid sequence. Story B fixes that.

## Inventory

| Item | Value |
|---|---|
| Characteristic YAML | 277 |
| Generated characteristic directories | 111 |
| Also listed in `generated/errors.json` | 10 of those names |
| Overrides | `protocol_mode`, `device_name`, `service_changed`, `volume_state` |
| Blacklist | `tools/gss_ir/characteristics.json` empty |
| `generated/errors.json` | 176 (`range` 92, `unit` 28, `struct_ref` 25, `fixed_size` 23, `sentinel` 3, `characteristic_uuid` 2, `wire_type` 2, `utf8` 1) |
| GATT service YAML | `service_uuids.yaml` (75: `uuid`, `name`, `id`). Not generated |
| Permitted characteristics | 4 `*_permitted_characteristics.yaml` files. Characteristic ids only. Not generated |

## Stories

One `Not started` story at a time, dependencies `Complete`.

| Story | Status | Depends on |
|---|---|---|
| A. Design docs match this plan | Complete | — |
| B. Every GSS characteristic decodes and encodes by name and by assigned UUID | Not started | A |
| C. Emit the service YAML fields that exist | Not started | A |
| D. Those YAML rows are all in the build | Not started | C |

### B

Done when every `org.bluetooth.characteristic.*.yaml` has `btsig/generated/<name>/` or `btsig/override/<name>/`, `generated/errors.json` is empty or each remainder has an approved override, a 16-bit assigned UUID and its SIG base form select that codec, any other UUID returns `BTSIG_UNKNOWN_UUID`, and these pass:

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
python -m pytest tests/tools/gss_ir --noconftest -q
```

Order: `unit`, `range`, `struct_ref`, `fixed_size`, then `sentinel`, `wire_type`, `utf8`, `characteristic_uuid`.
UTF-8: reject invalid sequences. `capacity` is the schema maximum, or 512 when the schema gives none.

### C

Emit only the fields in the YAML:

- `bluetooth_sig/assigned_numbers/uuids/service_uuids.yaml`: `uuid`, `name`, `id`. Lookup by UUID and by id.
- Each `*_permitted_characteristics.yaml`: the characteristic ids listed. No added flag.

Gate: `org.bluetooth.service.battery_service` is `0x180F`. The environmental-sensing permitted list matches its YAML. Second run is byte-identical.

### D

Done when every `service_uuids.yaml` entry and every permitted-characteristic file is in the build. Failures are an explicit list. Generation continues.
