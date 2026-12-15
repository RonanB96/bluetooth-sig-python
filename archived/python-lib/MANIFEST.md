# Archived Python product manifest

## Source

- Branch: `v2_dev`
- Source commit: `92ba1735`
- Scope: the former Python runtime and its product-specific support files
- Status: frozen historical reference

## Retained layout

| Archive path | Historical source | Purpose |
| --- | --- | --- |
| `src/` | Root `src/` | Python package source and type marker |
| `tests/` | Root legacy `tests/` areas | Runtime, documentation, benchmark, and integration tests |
| `examples/` | Root Python examples | BLE backends, connection managers, utilities, and benchmarks |
| `scripts/` | Root Python-product and legacy docs scripts | Runtime generators, diagnostics, validation, coverage, and benchmark tooling |
| `stubs/` | Root `stubs/` | Third-party type stub used by the archived examples |
| `pyproject.toml` | Root package metadata | Historical dependencies, packaging, pytest, lint, and docs configuration |
| `hatch_build.py` | Root build hook | Historical Hatch submodule initialisation |
| `workflows/test-coverage.yml` | Root `.github/workflows/test-coverage.yml` | Historical coverage, benchmark, Playwright, docs, and deployment automation |
| `workflows/release.yml` | Root `.github/workflows/release.yml` | Historical package build and PyPI release automation |
| `metadata/docs-performance.gitkeep` | Root `docs/source/_static/performance/.gitkeep` | Historical benchmark-documentation placeholder |

## Active-tree boundary

Active code, tests, examples, scripts, documentation, and workflows remain outside
this directory only when they support the C11 library or `tools/`. GitHub Actions
does not install this snapshot or run the archived tests.
