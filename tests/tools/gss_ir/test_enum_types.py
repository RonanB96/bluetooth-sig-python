"""Identical GSS value tables receive one C enumeration name."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.gss_ir.emit_cpp import emit_characteristics
from tools.gss_ir.enum_types import EnumerationTypeError, assign_enumeration_names, assign_gss_enumerations
from tools.gss_ir.generate import generate_characteristics
from tools.gss_ir.sources.gss import read_characteristic

ROOT = Path(__file__).resolve().parents[3]
GSS = ROOT / "bluetooth_sig/gss"
CHARACTERISTICS = ROOT / "tools/gss_ir/characteristics.json"


def _identifier(short: str) -> str:
    return f"org.bluetooth.characteristic.{short}"


def _load_gss() -> tuple:
    documents = []
    for path in sorted(GSS.glob("org.bluetooth.characteristic.*.yaml")):
        documents.append(read_characteristic(path, source_path=path.relative_to(ROOT).as_posix()))
    return tuple(documents)


def test_all_gss_value_tables_share_four_enumerations() -> None:
    assigned = assign_gss_enumerations(_load_gss())
    names = [item.name for item in assigned]
    assert len(names) == len(set(names))
    shared = {item.name: item.characteristics for item in assigned if len(item.characteristics) > 1}
    assert shared == {
        "btsig_cooking_step_index": (
            _identifier("cooking_step_status"),
            _identifier("recipe_parameters"),
        ),
        "btsig_measurement_status": (
            _identifier("blood_pressure_measurement"),
            _identifier("intermediate_cuff_pressure"),
        ),
        "btsig_month": (
            _identifier("date_of_birth"),
            _identifier("date_of_threshold_assessment"),
        ),
        "btsig_user_id": (
            _identifier("blood_pressure_measurement"),
            _identifier("intermediate_cuff_pressure"),
        ),
    }


def test_duplicate_enumeration_name_is_rejected() -> None:
    groups = (
        ("left", (("org.bluetooth.characteristic.alpha", "flags", "btsig_flags"),)),
        ("right", (("org.bluetooth.characteristic.alpha", "flags", "btsig_flags"),)),
    )

    with pytest.raises(EnumerationTypeError, match="btsig_alpha_flags names two enumerations"):
        assign_enumeration_names(groups, set())


def test_emitted_month_enumeration_is_defined_once(tmp_path: Path) -> None:
    generate_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    emitted = emit_characteristics(CHARACTERISTICS, root=ROOT, output_root=tmp_path)
    headers = [path for path, payload in emitted.items() if path.endswith(".h") and b"enum btsig_month {" in payload]
    assert headers == ["btsig/generated/enumerations/include/btsig/enumerations.h"]
    birth = emitted["btsig/generated/date_of_birth/include/btsig/date_of_birth.h"].decode()
    assessed_path = "btsig/generated/date_of_threshold_assessment/include/btsig/date_of_threshold_assessment.h"
    assessed = emitted[assessed_path].decode()
    assert '#include "btsig/enumerations.h"' in birth
    assert '#include "btsig/enumerations.h"' in assessed
    assert "enum btsig_month month;" in birth
    assert "enum btsig_month month;" in assessed
    assert "enum btsig_month {" not in birth
    assert "enum btsig_month {" not in assessed
