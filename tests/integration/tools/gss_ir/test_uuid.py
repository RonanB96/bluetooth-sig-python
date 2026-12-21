"""The ``gatt_uuid`` wire type through the generated C codec."""

from __future__ import annotations

import subprocess
from pathlib import Path

from tools.gss_ir.emit_cpp import emit_characteristics
from tools.gss_ir.generate import generate_characteristics
from tools.gss_ir.normalise import Unsupported, normalise_identifier
from tools.gss_ir.v1 import WireType

ROOT = Path(__file__).resolve().parents[4]
CHARACTERISTICS = ROOT / "tools/gss_ir/characteristics.json"


def test_object_type_is_a_gatt_uuid_field() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.object_type")

    assert not isinstance(result, Unsupported)
    assert [field.wire_type for field in result.fields] == [WireType.GATT_UUID]


def test_descriptor_value_changed_keeps_a_trailing_gatt_uuid() -> None:
    result = normalise_identifier("org.bluetooth.characteristic.descriptor_value_changed")

    assert not isinstance(result, Unsupported)
    assert result.uuid == 0x2A7D
    assert result.fields[-1].wire_type is WireType.GATT_UUID
    assert result.fields[-1].name == "characteristic_uuid"


def test_generated_uuid_codec_round_trips_both_sizes(tmp_path: Path) -> None:
    generate_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    emitted = emit_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    includes = [ROOT / f"btsig/modules/{module}/include" for module in ("codec", "schema", "types", "wire")]
    includes.extend([ROOT / "btsig/modules/wire/src", tmp_path / "btsig/generated/object_type/include"])
    sources = [ROOT / "tests/integration/btsig/modules/codec/uuid_probe.c"]
    sources.extend(sorted((ROOT / "btsig/modules/codec/src").glob("*.c")))
    sources.extend(sorted((ROOT / "btsig/modules/wire/src").glob("*.c")))
    sources.extend(tmp_path / name for name in emitted if name.endswith("/object_type/src/object_type.c"))
    executable = tmp_path / "uuid-probe"
    command = ["cc", "-std=c11", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-Wshadow", "-Wundef"]
    command.extend(f"-I{directory}" for directory in includes)
    command.extend(str(source) for source in sources)
    command.extend(["-lm", "-o", str(executable)])
    compiled = subprocess.run(command, check=False, capture_output=True, text=True)
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    result = subprocess.run([str(executable)], check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout == "uuid: OK\n"
