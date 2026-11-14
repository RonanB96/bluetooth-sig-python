# Bluetooth SIG Schema Library

C11 library for Bluetooth SIG characteristic (and, as baseline, service) schema serialisation
and deserialisation. Generate from SIG YAML where possible; handwrite overrides where not.

**Working directory:** repository root.
**Integration branch:** `v2_dev` (do not merge into `main` until the migration is confirmed done).

## Quick Start

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
python -m pytest tests/tools/gss_ir --noconftest -q
```

## Canonical Guidance

Use `.github/copilot-instructions.md` as the single source of truth for project-wide rules.

Living architecture: `docs/source/explanation/architecture/decisions.md` (ADR-012 to ADR-015).
Active coverage plan: `.tmp/plan.md`.

Focused files in `.github/instructions/` (symlinked from `.cursor/rules/`):

- `bluetooth-gatt.instructions.md`
- `python-implementation.instructions.md` (build-time `tools/` only)
- `testing.instructions.md`
- `documentation.instructions.md`
