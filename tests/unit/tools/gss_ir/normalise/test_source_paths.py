"""Unit tests for supplement source-path precedence."""

from __future__ import annotations

from pathlib import Path

from pytest import MonkeyPatch

from tests.unit.support.test_fakes import FakeFileTree, make_characteristic
from tools.gss_ir.normalise import source_paths
from tools.gss_ir.normalise.ad import iter_ad_type_paths
from tools.gss_ir.normalise.assemble import iter_characteristic_paths
from tools.gss_ir.sources.errors import GssSourceError
from tools.gss_ir.sources.gss import GssCharacteristic

_SIG_NAME = "org.bluetooth.characteristic.battery_level.yaml"


def test_supplement_replaces_a_sig_document_and_adds_a_missing_one(unit_files: FakeFileTree) -> None:
    unit_files.write(f"bluetooth_sig/gss/{_SIG_NAME}", "characteristic: {}\n")
    unit_files.write(
        "bluetooth_sig/gss/org.bluetooth.characteristic.temperature.yaml",
        "characteristic: {}\n",
    )
    replacement = unit_files.write(f"tools/gss_ir/gss_supplement/{_SIG_NAME}", "characteristic: {}\n")
    added = unit_files.write(
        "tools/gss_ir/gss_supplement/org.bluetooth.characteristic.volume_state.yaml",
        "characteristic: {}\n",
    )

    paths = iter_characteristic_paths(unit_files.root)

    assert replacement in paths
    assert added in paths
    assert unit_files.root / "bluetooth_sig/gss" / _SIG_NAME not in paths
    assert len(paths) == 3


def test_identifier_index_uses_first_valid_document(
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    first = unit_files.write("bluetooth_sig/gss/a.yaml", "")
    second = unit_files.write("tools/gss_ir/gss_supplement/b.yaml", "")
    identifier = "org.bluetooth.characteristic.example"
    monkeypatch.setattr(source_paths, "iter_characteristic_paths", lambda root: (second, first))

    def read_characteristic(path: Path, *, source_path: str) -> GssCharacteristic:
        if path == second:
            raise GssSourceError("broken")
        return make_characteristic(identifier=identifier)

    monkeypatch.setattr(source_paths, "read_characteristic", read_characteristic)
    source_paths._paths_by_identifier.cache_clear()

    assert source_paths._paths_by_identifier(str(unit_files.root)) == {identifier: str(first)}


def test_ad_type_paths_return_only_advertising_documents(unit_files: FakeFileTree) -> None:
    first = unit_files.write("tools/gss_ir/ad_supplement/org.bluetooth.ad_type.sample_signal.yaml", "ad_type: {}\n")
    second = unit_files.write("tools/gss_ir/ad_supplement/org.bluetooth.ad_type.other_signal.yaml", "ad_type: {}\n")
    unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.characteristic.battery_level.yaml",
        "characteristic: {}\n",
    )
    unit_files.write("tools/gss_ir/ad_supplement/org.bluetooth.ad_type.notes.txt", "notes\n")

    profile = unit_files.write(
        "tools/gss_ir/ad_profile_supplement/org.bluetooth.ad_type.profile_signal.yaml",
        "ad_type: {}\n",
    )

    assert iter_ad_type_paths(unit_files.root) == (profile, second, first)


def test_ad_type_paths_are_empty_when_the_directory_is_absent(unit_files: FakeFileTree) -> None:
    assert iter_ad_type_paths(unit_files.root) == ()


def test_ad_type_paths_ignore_a_directory_of_other_names(unit_files: FakeFileTree) -> None:
    unit_files.write("tools/gss_ir/ad_supplement/readme.yaml", "ad_type: {}\n")

    assert iter_ad_type_paths(unit_files.root) == ()
