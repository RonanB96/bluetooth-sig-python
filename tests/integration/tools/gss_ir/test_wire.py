"""The wire module's bit helpers and medical-float conversion."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def test_wire_helpers_and_medfloat_probe(tmp_path: Path) -> None:
    sources = [ROOT / "tests/integration/btsig/modules/wire/wire_probe.c"]
    sources.extend(sorted((ROOT / "btsig/modules/wire/src").glob("*.c")))
    includes = [ROOT / f"btsig/modules/{module}/include" for module in ("schema", "types", "wire")]
    includes.append(ROOT / "btsig/modules/wire/src")
    executable = tmp_path / "wire-probe"
    command = ["cc", "-std=c11", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-Wshadow", "-Wundef"]
    command.extend(f"-I{directory}" for directory in includes)
    command.extend(str(source) for source in sources)
    command.extend(["-lm", "-o", str(executable)])
    compiled = subprocess.run(command, check=False, capture_output=True, text=True)
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    result = subprocess.run([str(executable)], check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout == "wire: OK\n"
