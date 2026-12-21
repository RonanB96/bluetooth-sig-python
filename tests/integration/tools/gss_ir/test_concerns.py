"""The stored-row layout: the codec's default domain matches the generator's."""

from __future__ import annotations

import subprocess
from pathlib import Path

from tools.gss_ir.emit_cpp import concern_data_octets, wire_domain
from tools.gss_ir.v1 import WireType

ROOT = Path(__file__).resolve().parents[4]
# btsig_concern bit order in descriptor.h.
CONCERN_NAMES = (
    "RANGE",
    "FLAGS_MASK",
    "SCALE",
    "UNIT",
    "SENTINELS",
    "ALLOWED",
    "UTF8",
    "SLICE",
    "ARRAY",
    "PRESENCE_CODES",
)


def test_codec_domain_equals_the_generator_domain(tmp_path: Path) -> None:
    sources = [ROOT / "tests/integration/btsig/modules/codec/domain_probe.c"]
    sources.extend(sorted((ROOT / "btsig/modules/codec/src").glob("*.c")))
    sources.extend(sorted((ROOT / "btsig/modules/wire/src").glob("*.c")))
    includes = [ROOT / f"btsig/modules/{module}/include" for module in ("codec", "schema", "types", "wire")]
    includes.extend([ROOT / "btsig/modules/codec/src", ROOT / "btsig/modules/wire/src"])
    executable = tmp_path / "domain-probe"
    command = ["cc", "-std=c11", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-Wshadow", "-Wundef"]
    command.extend(f"-I{directory}" for directory in includes)
    command.extend(str(source) for source in sources)
    command.extend(["-lm", "-o", str(executable)])
    compiled = subprocess.run(command, check=False, capture_output=True, text=True)
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    result = subprocess.run([str(executable)], check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr

    wires = list(WireType)
    seen = 0
    concern_lines = [line for line in result.stdout.splitlines() if line.startswith("concern ")]
    assert len(concern_lines) == len(CONCERN_NAMES)
    for line in concern_lines:
        _, bit, macro_octets, codec_octets = line.split()
        expected = concern_data_octets(CONCERN_NAMES[int(bit)])
        assert (int(macro_octets), int(codec_octets)) == (expected, expected), line
    for line in (line for line in result.stdout.splitlines() if not line.startswith("concern ")):
        type_index, width, minimum, maximum = (int(part) for part in line.split())
        assert wire_domain(wires[type_index], width) == (minimum, maximum), line
        seen += 1
    assert seen >= len(wires)
