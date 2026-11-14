---
description: SIG sources, GSS IR generation, and btsig characteristic codecs
globs: btsig/**/*,tools/gss_ir/**/*.py,generated/**/*
alwaysApply: false
applyTo: "btsig/**/*,tools/gss_ir/**/*.py,generated/**/*"
---

# Bluetooth SIG Schema Guidelines

Rules: `copilot-instructions.md`. Contract: ADR-012 to ADR-015 and `.tmp/plan.md`.
SIG YAML in `bluetooth_sig/` and text in `.tmp/sig-specs/` are the sources. Do not edit generated C.

## Pipeline

1. `tools/gss_ir/sources/` is the only YAML reader.
2. Normaliser writes `generated/`, including `errors.json` (`rule`, `detail`). Generation continues.
3. `python -m tools.gss_ir.emit_cpp` writes `btsig/generated/<name>/`.
4. `btsig/override/<name>/` replaces that name. Current: `device_name`, `protocol_mode`, `service_changed`, `volume_state`.
5. Decode/encode is `btsig_codec_decode` / `btsig_codec_encode`. Member type: ADR-013.

On `errors.json`: extend the grammar, fix the Assigned Numbers map, or stop for an approved override. Do not hand-copy field layouts.

## Services

Emit only the fields in `assigned_numbers/uuids/service_uuids.yaml` (`uuid`, `name`, `id`) and in each `*_permitted_characteristics.yaml` (characteristic ids). Not emitted yet (`.tmp/plan.md` C–D).
