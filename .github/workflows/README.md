# GitHub Actions Workflows

This directory contains GitHub Actions workflows for automated testing, code quality checks, and releases.

## Workflows

### Test and Coverage (`test-coverage.yml`)

- **Triggers**: Push to `main`, Pull Requests to `main`
- **Purpose**: Benchmarks, documentation build, and GitHub Pages deploy
- The Python library pytest job is disabled. `btsig.yml` checks the C library.

### btsig (`btsig.yml`)

- **Triggers**: Push and pull requests to `main` and `v2_dev`
- **Purpose**: Format, build, and clang-tidy the `btsig` library
- **Checks**:
  - `clang-format-18` with `btsig/.clang-format` on every C file under `btsig` and `examples/characteristic_api`, skipping build directories
  - CMake build of the library from `btsig/modules`, then the sample programs from `examples/characteristic_api`, with `-Werror`
  - `clang-tidy-18` using `btsig/.clang-tidy` on every translation unit in the library and sample compile databases

### Lint and Code Quality (`lint-check.yml`)

- **Triggers**: Push and pull requests to `main` and `v2_dev`
- **Python**: 3.12 (latest supported)
- **Purpose**: Ensure code quality and consistent formatting
- **Tools**:
  - **ruff**: Formatting and linting of `src/`, `tests/`, `examples/`, and `tools/`
  - **mypy**: strict for production code and `tools/`, lenient for tests/examples
- **Environment Setup**: All tools run via `python -m` to ensure proper configuration loading

### Release (`release.yml`)

- **Trigger**: Push of a `v*.*.*` tag (e.g. `v0.1.0`)
- **Purpose**: Build, publish to PyPI, and create a GitHub Release
- **Jobs**:
  1. **build** — builds sdist + wheel using `hatchling`, verifies with `twine check`
  2. **publish-pypi** — publishes to PyPI via trusted publisher (OIDC). Requires the `pypi` GitHub environment.
  3. **github-release** — generates release notes with `git-cliff` and creates a GitHub Release with the distribution artefacts.
- **Prerequisites**: The repository must have a `pypi` environment configured with PyPI trusted publisher credentials.

## Local Development

```bash
git submodule update --init --recursive
pip install -e ".[dev]"

# Regenerate characteristic C sources
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json

# Build the C library sample (same tree as btsig.yml)
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build

# IR / tooling tests
python -m pytest tests/tools/gss_ir --noconftest -q

# Python tooling lint (tools/, tests/, examples/)
./scripts/lint.sh --all
```

## Environment Setup Requirements

### For Copilot Coding Agent

1. **Python 3.11+**, CMake, Ninja, and `clang-format-18` / `clang-tidy-18` as used by `btsig.yml`
1. **Git submodule** `bluetooth_sig` initialised
1. **Package installation** for tooling: `pip install -e ".[dev]"`
1. Prefer `python -m` for Python tools

### Key Environment Dependencies

- `bluetooth_sig` submodule is the build-time SIG YAML input for `tools/gss_ir`
- C lint config is `btsig/.clang-tidy`; format config is `btsig/.clang-format`
- Ruff and mypy settings for `tools/` live in `pyproject.toml`

## Notes

- The Python library pytest coverage job is disabled. `btsig.yml` is the primary library check.
- Migration work targets `v2_dev`. Do not merge that line into `main` until confirmed.
