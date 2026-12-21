"""Unit tests for normaliser assembly interfaces."""

from __future__ import annotations

import pytest
from pytest import MonkeyPatch

from tests.unit.support.test_fakes import FakeFileTree, make_characteristic, make_ir_document
from tools.gss_ir.normalise import assemble
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.sources.gss import GssField


def _build(unit_files: FakeFileTree, *fields: GssField) -> object:
    return assemble._build_fields(
        fields,
        {},
        root=unit_files.root,
        units={},
        stack=frozenset(),
        identifier="org.bluetooth.characteristic.example",
        defined=frozenset(),
    )


def test_count_prefixed_array_requires_its_declared_count(unit_files: FakeFileTree) -> None:
    unresolved = _build(
        unit_files,
        GssField(field="Flags", type_text="uint8", size="1", description=""),
        GssField(field="Codes", type_text="uint8[Count]", size="Count * 1", description=""),
    )
    resolved = _build(
        unit_files,
        GssField(field="Count", type_text="uint8", size="1", description=""),
        GssField(field="Codes", type_text="uint8[Count]", size="Count * 1", description=""),
    )

    assert isinstance(unresolved, Unsupported)
    assert unresolved.rule == "array"
    assert not isinstance(resolved, Unsupported)
    assert resolved[1].array is not None and resolved[1].array.count_prefixed


def test_assembly_rejects_tail_values_with_siblings(unit_files: FakeFileTree) -> None:
    utf8 = _build(
        unit_files,
        GssField(field="Name", type_text="utf8s", size="variable", description=""),
        GssField(field="Tail", type_text="uint8", size="1", description=""),
    )
    uuid = _build(
        unit_files,
        GssField(field="Object", type_text="gatt_uuid", size="16", description=""),
        GssField(field="Tail", type_text="uint8", size="1", description=""),
    )

    trailing_uuid = _build(
        unit_files,
        GssField(field="Flags", type_text="uint16", size="2", description=""),
        GssField(field="Characteristic UUID", type_text="gatt_uuid", size="2 or 16", description=""),
    )

    assert isinstance(utf8, Unsupported) and utf8.rule == "utf8"
    assert isinstance(uuid, Unsupported) and uuid.rule == "gatt_uuid"
    assert not isinstance(trailing_uuid, Unsupported)
    assert [field.wire_type.value for field in trailing_uuid] == ["uint16", "gatt_uuid"]


@pytest.mark.parametrize("failure", ["reader", "missing_uuid", "cycle"])
def test_normalise_path_turns_source_contract_failures_into_unsupported(
    failure: str,
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    identifier = "org.bluetooth.characteristic.example"
    source = make_characteristic(identifier=identifier)
    path = unit_files.root / f"bluetooth_sig/gss/{identifier}.yaml"
    if failure == "reader":
        monkeypatch.setattr(
            assemble, "read_characteristic", lambda *args, **kwargs: (_ for _ in ()).throw(OSError("gone"))
        )
    else:
        monkeypatch.setattr(assemble, "read_characteristic", lambda *args, **kwargs: source)
    monkeypatch.setattr(assemble, "_assigned_numbers", lambda root: ({}, {}))

    result = assemble.normalise_path(
        path,
        root=unit_files.root,
        stack=frozenset({identifier} if failure == "cycle" else ()),
    )

    assert isinstance(result, Unsupported)
    assert (
        result.rule
        == {
            "reader": "gss_reader",
            "missing_uuid": "characteristic_uuid",
            "cycle": "struct_ref",
        }[failure]
    )


def test_normalise_identifier_uses_index_only_when_direct_path_is_absent(
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    identifier = "org.bluetooth.characteristic.supplemented"
    path = unit_files.root / "tools/gss_ir/gss_supplement" / f"{identifier}.yaml"
    monkeypatch.setattr(assemble, "_paths_by_identifier", lambda root: {identifier: str(path)})
    expected = make_ir_document(identifier=identifier)
    monkeypatch.setattr(assemble, "normalise_path", lambda candidate, *, root: expected)

    result = assemble.normalise_identifier(identifier, root=unit_files.root)

    assert result == expected
