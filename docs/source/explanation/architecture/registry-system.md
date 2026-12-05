# Build-time SIG Sources

Runtime C does not read YAML. `bluetooth_sig/` is a read-only submodule.

| Source | Role |
|---|---|
| `bluetooth_sig/gss/org.bluetooth.characteristic.*.yaml` | Characteristic layouts |
| `bluetooth_sig/assigned_numbers/uuids/characteristic_uuids.yaml` | Characteristic UUIDs |
| `bluetooth_sig/assigned_numbers/uuids/units.yaml` | Units |
| `bluetooth_sig/assigned_numbers/uuids/service_uuids.yaml` | GATT service `uuid`, `name`, `id` |
| `bluetooth_sig/assigned_numbers/profiles_and_services/**/*permitted_characteristics.yaml` | Permitted characteristic ids. No mandatory/optional flag |
| `bluetooth_sig/assigned_numbers/uuids/service_class.yaml` | SDP class IDs. Not the GATT service table |

`tools/gss_ir/sources/` → normaliser → `generated/` → `emit_cpp` → `btsig/generated/<name>/`.
`generated/errors.json` lists `identifier`, `source_path`, `rule`, `detail`. Generation continues.
Service tables are not emitted yet (`.tmp/plan.md` stories C–D).
