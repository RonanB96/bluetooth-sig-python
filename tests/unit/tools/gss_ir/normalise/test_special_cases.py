"""Unit tests for one-off unsupported-result classification."""

from __future__ import annotations

from pathlib import Path

from pytest import MonkeyPatch

from tests.unit.support.test_fakes import FakeFileTree, make_characteristic
from tools.gss_ir.normalise import special_cases
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.normalise.struct_ref import UNNAMED_REFERENCE
from tools.gss_ir.sources import GssCharacteristic, GssField


def _unsupported(detail: str = "unsupported 123") -> Unsupported:
    return Unsupported(rule="range", detail=detail)


def test_special_cases_keep_one_occurrence_and_drop_repeated_shapes(monkeypatch: MonkeyPatch) -> None:
    paths = tuple(Path(f"/repo/org.bluetooth.characteristic.{name}.yaml") for name in ("one", "shared_a", "shared_b"))
    results = {
        paths[0].resolve(): _unsupported("unique 7"),
        paths[1].resolve(): _unsupported("shared 11"),
        paths[2].resolve(): _unsupported("shared 99"),
    }
    monkeypatch.setattr(special_cases, "iter_characteristic_paths", lambda root: paths)
    monkeypatch.setattr(special_cases, "normalise_path", lambda path, *, root: results[path.resolve()])
    monkeypatch.setattr(
        special_cases,
        "read_characteristic",
        lambda path, *, source_path: make_characteristic(identifier=f"org.bluetooth.characteristic.{path.stem}"),
    )

    records = special_cases.special_cases(Path("/repo"))

    assert [record["identifier"] for record in records] == ["org.bluetooth.characteristic.one"]


def test_special_cases_keep_every_missing_uuid(monkeypatch: MonkeyPatch, unit_files: FakeFileTree) -> None:
    paths = (
        unit_files.root / "org.bluetooth.characteristic.first.yaml",
        unit_files.root / "org.bluetooth.characteristic.second.yaml",
    )
    monkeypatch.setattr(special_cases, "iter_characteristic_paths", lambda root: paths)
    monkeypatch.setattr(
        special_cases,
        "normalise_path",
        lambda path, *, root: Unsupported(
            rule="characteristic_uuid",
            detail="missing UUID for org.bluetooth.characteristic.example",
        ),
    )
    monkeypatch.setattr(
        special_cases,
        "read_characteristic",
        lambda path, *, source_path: make_characteristic(identifier=f"org.bluetooth.characteristic.{path.stem}"),
    )

    records = special_cases.special_cases(unit_files.root)

    assert {record["identifier"] for record in records} == {
        "org.bluetooth.characteristic.first",
        "org.bluetooth.characteristic.second",
    }


def test_field_section_links_share_a_signature_and_prose_without_a_link_stays(
    monkeypatch: MonkeyPatch,
) -> None:
    names = ("field_a", "field_b", "prose")
    paths = tuple(Path(f"/repo/org.bluetooth.characteristic.{name}.yaml") for name in names)
    unnamed = Unsupported(rule="struct_ref", detail=UNNAMED_REFERENCE)
    field_link = "See \\autoref{sec:org.bluetooth.characteristic.csc_measurement/field/wheel_revolution_data}."
    prose = "The list format is defined in IEEE 11073-20601."

    def read(path: Path, *, source_path: str) -> GssCharacteristic:
        description = prose if path.stem.endswith("prose") else field_link
        return GssCharacteristic(
            identifier=f"org.bluetooth.characteristic.{path.stem}",
            name="Target",
            description="Synthetic target.",
            fields=(GssField(field="Payload", type_text="struct", size="0", description=description),),
            source_path=source_path,
            value_tables=(),
            defined_names=(),
        )

    monkeypatch.setattr(special_cases, "iter_characteristic_paths", lambda root: paths)
    monkeypatch.setattr(special_cases, "normalise_path", lambda path, *, root: unnamed)
    monkeypatch.setattr(special_cases, "read_characteristic", read)

    records = special_cases.special_cases(Path("/repo"))

    assert [record["identifier"] for record in records] == ["org.bluetooth.characteristic.prose"]
