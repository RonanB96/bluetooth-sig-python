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
  - CMake build of the library and `examples/characteristic_api`
  - C unit, integration and system tests under `tests/c`, including a GCC sanitised run
  - `clang-tidy-18` using `btsig/.clang-tidy` on every translation unit in the library and sample compile databases

### Lint and Code Quality (`lint-check.yml`)

- **Triggers**: Push and pull requests to `main` and `v2_dev`
- **Python**: 3.12 (latest supported)
- **Purpose**: Ensure code quality and consistent formatting
- **Tools**:
  - **ruff**: formatting and linting for `tests/`, `examples/`, `scripts/`, and `tools/`
  - **mypy**: strict checking for `tools/`
- **Environment Setup**: All tools run via `python -m` to ensure proper configuration loading

### Release (`release.yml`)

- **Trigger**: Push of a `v*.*.*` tag (e.g. `v0.1.0`)
- **Purpose**: Create a GitHub Release for the tag. The codec is C and is not published as a Python package.

## Local Development

```bash
git submodule update --init --recursive
pip install --group dev

# Regenerate characteristic C sources
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json

# Build the C library sample (same tree as btsig.yml)
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build

# IR / tooling tests
python -m pytest tests/ -q

# C runtime tests
cmake -S tests/c -B .tmp/btsig-c-tests -G Ninja
cmake --build .tmp/btsig-c-tests
ctest --test-dir .tmp/btsig-c-tests --output-on-failure

# Python tooling lint (tools/, tests/, examples/)
./scripts/lint.sh --all
```

## Environment Setup Requirements

### For Copilot Coding Agent

1. Python 3.12, CMake, Ninja, cmocka, and `clang-format-18` / `clang-tidy-18` as used by
   `btsig.yml`
1. **Git submodule** `bluetooth_sig` initialised
1. **Package installation** for tooling: `pip install --group dev`
1. Prefer `python -m` for Python tools

### Key Environment Dependencies

- `bluetooth_sig` submodule is the build-time SIG YAML input for `tools/gss_ir`
- C lint config is `btsig/.clang-tidy`; format config is `btsig/.clang-format`
- Ruff and mypy settings for `tools/` live in `pyproject.toml`

## Notes

- The Python library pytest coverage job is disabled. `btsig.yml` is the primary library check.
- Migration work targets `v2_dev`. Do not merge that line into `main` until confirmed.
