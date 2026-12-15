# GitHub Actions Workflows

This directory contains GitHub Actions workflows for automated testing, code quality checks, and documentation.

## Workflows

### Documentation (`test-coverage.yml`)

- **Triggers**: Pushes and pull requests to `main` and `v2_dev`
- **Purpose**: Generate current schema outputs, build Sphinx documentation with warnings as errors, and deploy `main` to GitHub Pages

### btsig (`btsig.yml`)

- **Triggers**: Push and pull requests to `main` and `v2_dev`
- **Purpose**: Format, build, and clang-tidy the `btsig` library
- **Checks**:
  - clang-format 18 from the `tools` dependency group with `btsig/.clang-format` on all active C
    and header files
  - GCC and Clang CMake builds of the library and characteristic sample, plus a GCC run of the
    advertising sample's payload mode
  - Active Python tooling tests under `tests/`
  - C unit, integration and system tests under `tests/c`, including a GCC sanitised run
  - `clang-tidy-18` using `btsig/.clang-tidy` on the library and characteristic sample

### Formatting and Static Analysis (`lint-check.yml`)

- **Triggers**: Push and pull requests to `main` and `v2_dev`
- **Python**: 3.12 (latest supported)
- **Purpose**: Ensure code quality and consistent formatting
- **Tools**:
  - **Ruff**: formatting, lint and Google-style docstring checks for active Python
  - **mypy**: strict checking for `tools/`
  - **ShellCheck**: checks all tracked active shell scripts
- **Environment Setup**: The jobs install the `dev` dependency group and invoke the repository
  scripts so local and CI checks use the same entry points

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

# Python and shell static analysis
./scripts/format.sh --check
./scripts/lint.sh --all
```

## Key environment dependencies

- `bluetooth_sig` submodule is the build-time SIG YAML input for `tools/gss_ir`
- C lint config is `btsig/.clang-tidy`; format config is `btsig/.clang-format`
- Ruff and mypy settings for `tools/` live in `pyproject.toml`

## Notes

- Migration work targets `v2_dev`. Do not merge that line into `main` until confirmed.
