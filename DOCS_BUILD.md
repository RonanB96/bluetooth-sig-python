# Documentation build

The Sphinx sources describe the C11 library and build-time Python generator. The former Python
runtime remains under `archived/python-lib/` and is not scanned into the current documentation.

## Install

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --group docs
```

Activate the environment using the command for the host platform.

## Build

```bash
sphinx-build -b html -W docs/source docs/build/html
```

Before Sphinx reads the sources, `docs/source/conf.py` runs
`scripts/generate_char_service_list.py`. That script derives
`docs/source/reference/characteristics.md` from:

- `generated/classification.json`;
- `generated/MANIFEST.json`;
- `generated/errors.json`;
- the assigned AD type YAML.

Run the C generation commands before building when the generated artefacts are absent or stale:

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
```

## Serve locally

```bash
sphinx-build -b html docs/source docs/build/html
python -m http.server -d docs/build/html 8000
```

For live reload:

```bash
sphinx-autobuild docs/source docs/build/html
```

## Validate a documentation change

```bash
sphinx-build -b html -W docs/source docs/build/html
python scripts/generate_char_service_list.py
.venv/bin/rstcheck --report-level WARNING <file>
```

`rstcheck` is required only for reStructuredText; the repository's maintained documents are
Markdown.

## Documentation ownership

| Area | Source of truth |
| --- | --- |
| Runtime capabilities | `btsig/` C and CMake sources |
| Generated coverage | `generated/classification.json` and `generated/errors.json` |
| IR contract | `tools/gss_ir/README.md` |
| Supplement authoring | `tools/gss_ir/ad_supplement/README.md` and `tools/gss_ir/gss_supplement/format.md` |
| Architecture decisions | `docs/source/explanation/architecture/decisions.md` |
| Active work | `.tmp/plan.md` |

Do not duplicate generated counts in prose unless the page is explicitly a dated measurement.
