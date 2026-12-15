# Build the library from source

This tutorial builds the C11 library and runs the characteristic sample. It requires:

- the `bluetooth_sig/` Git submodule;
- Python with dependency groups supported by the installed `pip`;
- CMake 3.24 or newer;
- a C11 compiler;
- Ninja.

The C test suite additionally requires cmocka.

## 1. Prepare the checkout

```bash
git submodule update --init --recursive
python -m venv .venv
source .venv/bin/activate
python -m pip install --group tools
```

On Windows, activate the environment with `.venv\Scripts\Activate.ps1`.

## 2. Generate C sources

```bash
python -m tools.gss_ir.generate tools/gss_ir/characteristics.json
python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json
```

Generation first writes canonical IR below `generated/ir/1/`. Emission then writes C headers and
translation units below `btsig/generated/`. Do not edit either generated tree by hand.

## 3. Configure and build

```bash
cmake -S examples/characteristic_api -B .tmp/btsig-sample-build -G Ninja
cmake --build .tmp/btsig-sample-build
```

## 4. Run the sample

```bash
.tmp/btsig-sample-build/characteristic_api_c
```

The command ends with `sample ok`.

## Next step

Continue to [Quick Start](quickstart.md) to call a generated API from C.
