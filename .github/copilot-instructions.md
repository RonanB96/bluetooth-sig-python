---
description: Core project layout, non-negotiable rules, workflow, and quality gates
alwaysApply: true
---

# Bluetooth SIG Schema Library

C11 characteristic and Advertising Data schema codec. A selected generated characteristic plus
bytes returns the value the schema defines. Encode is the reverse. Public characteristic lookup
by assigned 16-bit UUID and SIG-base 128-bit expansion returns the generated codec. Unknown and
non-SIG UUIDs return BTSIG_UNKNOWN_UUID. Named decode and encode functions remain. Do not add
fields the schema does not define. Generate from source
documents; do not edit generated C.

## Project Layout

```
bluetooth_sig/          ← READ-ONLY submodule (SIG YAML). Never modify.
  gss/                  ← Characteristic YAML definitions
  assigned_numbers/     ← UUIDs, units, service class IDs
tools/gss_ir/           ← Build-time IR: sources → normalise → generate → emit C
generated/              ← IR output and errors.json (regenerated; do not hand-edit)
btsig/
  modules/              ← C11 types, schema, wire, codec, advertising
  generated/            ← Emitted characteristic, AD and assigned-number APIs
examples/                ← C characteristic and advertising samples
docs/source/explanation/architecture/decisions.md  ← Living ADRs (ADR-012 to ADR-017)
.tmp/plan.md            ← Active coverage execution plan (local)
```

## Non-Negotiable Rules

1. **YAML is read-only.** If generated C and YAML disagree, fix the generator or record an
   approved stop-gate exception — never edit `bluetooth_sig/`.
2. **No Bluetooth semantics by hand** without recorded authoritative input, transformation owner,
   and reproduction check (see `.tmp/plan.md` gates).
3. **No BLE stack imports** in `btsig/` (no host BLE backends inside the codec).
4. **No handwritten override is currently part of the build.** Do not add one without an approved
   architecture decision and matching CMake/source-selection support.
5. **Do not merge `v2_dev` into `main`** until the migration is done and the user confirms.
6. **Build-time Python** under `tools/` follows the project Python standards. The codec is C11.

## Workflow

1. **Research** — Cite official Bluetooth SIG specs (see "Fetching SIG Specs" below)
2. **Test** — Contract tests for IR; C sample or focused checks for codecs
3. **Implement** — Prefer normaliser/emitter changes over one-off overrides
4. **Validate** — Run quality gates for the touched surface
5. **Document** — Update ADRs or `.tmp/plan.md` when the boundary changes

## Quality Gates

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
python -m pytest tests/ -q
cmake -S tests/c -B .tmp/btsig-c-tests -G Ninja
cmake --build .tmp/btsig-c-tests
ctest --test-dir .tmp/btsig-c-tests --output-on-failure
# When touching tools Python:
./scripts/lint.sh --all
```

## Fetching SIG Specs

Adopted specification text is already in `.tmp/sig-specs/` (245 kept documents). Search that. Do not download the catalogue again.

- Index: `.tmp/sig-specs/manifest.json`. Use `disposition: kept`.
- Text: `.tmp/sig-specs/txt/<slug>_spec.txt`.
- For one title, open the kept entry with the highest numeric version (`1.10` is newer than `1.9`). Skip `not_needed`.
- Current Core text: `core-specification-6-3`. Supplement data types: `core-specification-supplement-15`. Do not search `core-specification-amended-*` unless that version was requested.
- Search the chosen file with `rg`. Read a short window around the hit. Do not load a Core or Mesh file whole.
- HTML text splits headings (`3.1`, then `.`, then the title) and uses pipe tables. PDF text keeps a heading on one line and uses spaced columns. Lines with long dot leaders are the contents list.

Assigned Numbers remain https://www.bluetooth.com/specifications/assigned-numbers/. Fetch a specification from https://www.bluetooth.com/specifications/specs/ only when that slug has no kept text file. Use the first public HTML link (`out/en`), not the locked cross-spec link, and do not guess the URL. Never `fetch_webpage` the listing page.

## Sub-Instructions

Detailed rules are in `.github/instructions/` (symlinked from `.cursor/rules/`):
- `bluetooth-gatt.instructions.md` — SIG sources, generation, overrides
- `python-implementation.instructions.md` — Python coding standards for `tools/`
- `testing.instructions.md` — Test structure and commands
- `documentation.instructions.md` — Doc style
