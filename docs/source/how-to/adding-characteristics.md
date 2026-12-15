# Add characteristic generation support

Add support in the normaliser or emitter instead of handwriting a generated layout. A schema is
blocked when `generated/errors.json` records the first unsupported normalisation rule.

## 1. Record the source

Identify the exact input:

- SIG GSS YAML under `bluetooth_sig/gss/`;
- a supplementary document under `tools/gss_ir/gss_supplement/`; or
- an assigned-number document used by the generator.

Do not edit `bluetooth_sig/`.

If a supplementary schema is required, follow
[`tools/gss_ir/gss_supplement/format.md`](https://github.com/RonanB96/bluetooth-sig-python/blob/main/tools/gss_ir/gss_supplement/format.md)
and cite the retained specification section.

## 2. Reproduce the blocker

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
```

Read the matching entry in `generated/errors.json`. Its `rule`, `detail`, identifier and source
path are the current production contract for the failure.

## 3. Fix the owning stage

Use the existing production boundaries:

- `tools/gss_ir/sources/` reads source documents;
- `tools/gss_ir/normalise/` converts prose and structures to IR;
- `tools/gss_ir/emission/` converts IR to C, CMake and Kconfig;
- `btsig/modules/` owns runtime wire and codec behaviour.

Prefer a general grammar capability that covers more than one schema. Do not special-case a source
layout unless the unsupported phrase or meaning is genuinely one-off and the policy in
`tools/gss_ir/special_cases.json` is updated intentionally.

## 4. Add focused tests

Add a normaliser or emitter unit test for the new grammar and an integration test when generated C
or runtime behaviour crosses the boundary.

```bash
python -m pytest tests/unit/tools/gss_ir/ -q
python -m pytest tests/integration/tools/gss_ir/ -q
```

## 5. Regenerate

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
```

Confirm the blocker disappeared, the characteristic's generated sources are present, and a
round-trip C test exercises the changed behaviour.

Do not hand-edit `generated/` or `btsig/generated/`.
