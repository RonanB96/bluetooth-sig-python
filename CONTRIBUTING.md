# Contributing

Contributions are welcome. Credit is given for every accepted change.

The supported library is the C11 schema codec under `btsig/`. Build-time tooling is Python under
`tools/gss_ir/`. The former Python runtime is under `archived/python-lib/` and is reference only.
Open migration pull requests against `v2_dev`, not `main`.

## Ways to contribute

- Report bugs with OS, toolchain versions, and reproduction steps
- Extend the normaliser or emitter so more characteristics generate cleanly
- Add an approved override under `btsig/override/` only after the architecture stop gate in
  `.tmp/plan.md`
- Improve documentation that describes the C library (Explanation pages and `btsig/README.md`)
- File focused issues for coverage gaps listed in `generated/errors.json`

## Local setup

```sh
git clone git@github.com:your_name_here/bluetooth-sig-python.git
cd bluetooth-sig-python/
git submodule update --init --recursive
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
```

Create a branch from up-to-date `v2_dev` for codec work:

```sh
git fetch origin
git checkout -b name-of-your-change origin/v2_dev
```

## Quality checks

```sh
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
python -m pytest tests/tools/gss_ir --noconftest -q
./scripts/format.sh --fix
./scripts/lint.sh --all
```

CI for the C library is `.github/workflows/btsig.yml`. Do not merge `v2_dev` into `main` until
the migration is done and confirmed.

## Pull request guidelines

1. Target `v2_dev` for `btsig/` and `tools/gss_ir/` changes.
2. Include focused tests or a sample build check for the touched surface.
3. Do not hand-edit `btsig/generated/` or invent Bluetooth semantics without recorded SIG sources.
4. Update ADR text or `.tmp/plan.md` when the product boundary changes.

## Provenance

Before changing Bluetooth field layouts, ranges, units, or membership, record the authoritative
SIG YAML or specification text, the transformation owner, and a regeneration check. See the gates
in `.tmp/plan.md`.

## Code of Conduct

This project uses the [Contributor Code of Conduct](code-of-conduct.md).
