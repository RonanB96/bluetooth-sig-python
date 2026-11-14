---
name: General Development Task
about: Standard template for btsig / gss_ir development tasks
title: '[TASK] '
labels: ['enhancement']
assignees: []
---

## Task Description

**Brief Summary:**
<!-- What needs to be done -->

**Motivation:**
<!-- Why this task exists -->

## Implementation Requirements

### Core Changes

- [ ] <!-- Paths under btsig/, tools/gss_ir/, tests/tools/, examples/characteristic_api/ -->
- [ ] <!-- Prefer normaliser/emitter changes over new overrides -->
- [ ] <!-- Record authoritative SIG source for any Bluetooth semantics -->

### Code Quality Standards

- [ ] Follow ADR-012 to ADR-015 and `.tmp/plan.md` gates
- [ ] Do not hand-edit `btsig/generated/` or invent field layouts
- [ ] Overrides under `btsig/override/` only after the architecture stop gate

## Testing Requirements

- [ ] `python -m pytest tests/tools/gss_ir --noconftest -q` when touching IR/tools
- [ ] Regenerate and build when touching generation or codecs:

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
```

- [ ] `./scripts/format.sh --check` and `./scripts/lint.sh --all` when touching Python tooling

## GitHub Workflow Compliance

- [ ] Target branch is `v2_dev` for codec migration work
- [ ] `btsig.yml` and other required checks are green
- [ ] Do not merge into `main` as part of this task unless explicitly requested

## Definition of Done

- [ ] Behaviour matches the recorded SIG source
- [ ] Focused gates above pass
- [ ] Docs or `.tmp/plan.md` updated if the boundary or coverage story changes

## References

- Assigned Numbers: https://www.bluetooth.com/specifications/assigned-numbers/
- Spec catalogue: https://www.bluetooth.com/specifications/specs/
- Local YAML: `bluetooth_sig/gss/`, `bluetooth_sig/assigned_numbers/`
- Spec text: `.tmp/sig-specs/`
- Living ADRs: `docs/source/explanation/architecture/decisions.md`
