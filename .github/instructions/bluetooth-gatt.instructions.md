---
description: SIG sources, GSS IR generation, and btsig characteristic codecs
globs: btsig/**/*,tools/gss_ir/**/*.py,generated/**/*
alwaysApply: false
applyTo: "btsig/**/*,tools/gss_ir/**/*.py,generated/**/*"
---

# Bluetooth SIG Schema Guidelines

Rules: `copilot-instructions.md`. Contract: ADR-012 to ADR-017 and `.tmp/plan.md`.
SIG YAML in `bluetooth_sig/` and text in `.tmp/sig-specs/` are the sources. Do not edit generated C.

## Pipeline

1. `tools/gss_ir/sources/` is the only YAML reader.
2. Normaliser writes `generated/`, including `errors.json` (`rule`, `detail`). Generation continues.
3. `python -m tools.gss_ir.emit_cpp` writes `btsig/generated/<name>/`.
4. No handwritten override directory is currently wired into the C build. Generator support for
   future overrides does not make one part of `btsig::btsig`.
5. Generated characteristic decode/encode wraps `btsig_codec_decode` / `btsig_codec_encode`.
   A schema that declares a sentinel also wraps `btsig_codec_encode_sentinel`.
   Member type: ADR-013.

On `errors.json`: extend the owning grammar or Assigned Numbers map, or record an unresolved stop
gate. Do not hand-copy field layouts.

## Services

Service UUID name lookup is generated from `assigned_numbers/uuids/service_uuids.yaml`. GATT
service membership tables are generated from `*_permitted_characteristics.yaml`. Battery Service
has no such YAML; its characteristic list comes from Battery Service 1.1 Table 3.1.
