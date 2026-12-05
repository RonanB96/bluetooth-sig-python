# What Problems It Solves

GSS YAML defines width, scale, unit, sentinels, and enumerations. The codec applies that schema and returns the represented value (ADR-013).

Temperature (`0x2A6E`) is `sint16`, little-endian, 0.01 °C, range −273.15 to 327.67. `0x8000` is not known. `btsig_decode_temperature` / `btsig_encode_temperature` apply that descriptor.

`service_uuids.yaml` is the GATT service UUID table (`uuid`, `name`, `id`). `*_permitted_characteristics.yaml` lists characteristic ids and has no mandatory/optional flag. Those tables are not generated yet (`.tmp/plan.md` stories C–D).
