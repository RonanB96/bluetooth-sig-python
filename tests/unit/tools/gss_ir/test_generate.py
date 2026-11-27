"""Unit tests for generation orchestration with mocked source interfaces."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from pytest import MonkeyPatch

from tests.unit.support.test_fakes import FakeFileTree, make_ir_document
from tools.gss_ir import generate
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.v1 import IrDocument


def test_blacklist_is_skipped_and_failures_are_recorded(unit_files: FakeFileTree, monkeypatch: MonkeyPatch) -> None:
    blacklist = unit_files.write("blacklist.json", json.dumps(["org.bluetooth.characteristic.temperature"]))
    paths = tuple(
        unit_files.write(
            f"bluetooth_sig/gss/org.bluetooth.characteristic.{name}.yaml",
            "characteristic: {}\n",
        )
        for name in ("temperature", "location_and_speed", "battery_level")
    )
    battery = make_ir_document(
        identifier="org.bluetooth.characteristic.battery_level",
        uuid=0x2A19,
    )

    def normalise(path: Path, *, root: Path) -> IrDocument | Unsupported:
        assert root == unit_files.root
        if path.stem.endswith("battery_level"):
            return battery
        return Unsupported(rule="range", detail="unsupported test fixture")

    monkeypatch.setattr(generate, "iter_characteristic_paths", lambda _root: paths)
    monkeypatch.setattr(generate, "normalise_path", normalise)
    monkeypatch.setattr(generate, "_sig_commit", lambda _root: "test-commit")
    monkeypatch.setattr(generate, "warn_handwritten_gss_overlaps", lambda _root: ())

    generated = generate.generate_characteristics(
        blacklist,
        root=unit_files.root,
        output_root=unit_files.root / "out",
    )

    assert "generated/ir/1/org.bluetooth.characteristic.temperature.json" not in generated
    errors = json.loads(generated["generated/errors.json"])
    recorded = {item["identifier"] for item in errors}
    assert "org.bluetooth.characteristic.temperature" not in recorded
    assert "org.bluetooth.characteristic.location_and_speed" in recorded
    assert "org.bluetooth.characteristic.battery_level" not in recorded


@pytest.mark.parametrize(
    ("content", "detail"),
    [
        ("not-json", "not JSON"),
        ("{}", "JSON array"),
        ('["same", "same"]', "duplicate"),
    ],
)
def test_load_blacklist_rejects_invalid_contracts(
    content: str,
    detail: str,
    unit_files: FakeFileTree,
) -> None:
    path = unit_files.write("blacklist.json", content)

    with pytest.raises(generate.GenerateError, match=detail):
        generate._load_blacklist(path)


def test_sig_commit_reports_process_and_empty_output_failures(monkeypatch: MonkeyPatch) -> None:
    def failed(*args: object, **kwargs: object) -> object:
        raise subprocess.CalledProcessError(1, "git")

    monkeypatch.setattr(generate.subprocess, "run", failed)
    with pytest.raises(generate.GenerateError, match="unavailable"):
        generate._sig_commit(Path("/repo"))

    monkeypatch.setattr(generate.subprocess, "run", lambda *args, **kwargs: type("Result", (), {"stdout": ""})())
    with pytest.raises(generate.GenerateError, match="empty"):
        generate._sig_commit(Path("/repo"))


@pytest.mark.parametrize("collision", ["identifier", "uuid"])
def test_generation_records_collisions_as_errors(
    collision: str,
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    first_path = unit_files.write("bluetooth_sig/gss/first.yaml", "")
    second_path = unit_files.write("bluetooth_sig/gss/second.yaml", "")
    first = make_ir_document(identifier="org.bluetooth.characteristic.first", uuid=1)
    second = make_ir_document(
        identifier="org.bluetooth.characteristic.first"
        if collision == "identifier"
        else "org.bluetooth.characteristic.second",
        uuid=1,
    )
    blacklist = unit_files.write("blacklist.json", "[]")
    monkeypatch.setattr(generate, "iter_characteristic_paths", lambda root: (first_path, second_path))
    monkeypatch.setattr(generate, "normalise_path", lambda path, *, root: first if path == first_path else second)
    monkeypatch.setattr(generate, "_sig_commit", lambda root: "commit")
    monkeypatch.setattr(generate, "warn_handwritten_gss_overlaps", lambda root: ())

    generated = generate.generate_characteristics(
        blacklist,
        root=unit_files.root,
        output_root=unit_files.root / "out",
    )

    errors = json.loads(generated["generated/errors.json"])
    assert len(errors) == 1
    assert errors[0]["rule"] == collision if collision == "identifier" else "characteristic_uuid"


def test_generate_rejects_blacklist_entries_not_in_the_source_set(
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    blacklist = unit_files.write("blacklist.json", '["org.bluetooth.characteristic.missing"]')
    monkeypatch.setattr(generate, "iter_characteristic_paths", lambda root: ())

    with pytest.raises(generate.GenerateError, match="not a characteristic"):
        generate.generate_characteristics(blacklist, root=unit_files.root)
