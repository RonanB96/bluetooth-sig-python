"""Unit tests for value-table resolution."""

from __future__ import annotations

from pathlib import Path

import pytest
from pytest import MonkeyPatch

from tests.unit.support.test_fakes import FakeFileTree, make_characteristic, make_value_table
from tools.gss_ir.normalise import Unsupported, value_tables
from tools.gss_ir.normalise.assemble import _build_fields, _resolve_value_table
from tools.gss_ir.normalise.value_tables import unapplied_prose_table
from tools.gss_ir.sources.gss import GssCharacteristic, GssField, GssValueTable
from tools.gss_ir.v1 import ValueSet


def test_bare_see_link_to_prose_is_unapplied() -> None:
    raw = GssField(
        field="User ID",
        type_text="uint8",
        size="0 or 1",
        description=(
            "See \\autoref{sec:org.bluetooth.characteristic.example/field/user_id}\n"
            "Present if bit 2 of Flags field is set to 1"
        ),
    )

    result = unapplied_prose_table(raw, {}, frozenset({"user_id"}))

    assert isinstance(result, Unsupported)
    assert result.detail == "field table org.bluetooth.characteristic.example/field/user_id has no values"


def test_referenced_table_reused_by_abstract_members(unit_files: FakeFileTree) -> None:
    table = make_value_table()
    description = r"Before \autoref{sec:org.bluetooth.characteristic.example/field/state}. After."
    fields = tuple(
        GssField(field=name, type_text="uint1", size="1", description=description) for name in ("First", "Second")
    )
    result = _build_fields(
        fields,
        {"state": table},
        root=unit_files.root,
        units={},
        stack=frozenset(),
        identifier="org.bluetooth.characteristic.example",
        defined=frozenset({"state"}),
    )
    assert not isinstance(result, Unsupported)
    assert [field.name for field in result] == ["first", "second"]
    assert all(field.description == description for field in result)
    assert all(field.value_set is ValueSet.ENUMERATION for field in result)
    assert all(
        [(item.name, item.value) for item in field.enumerators] == [("idle", 0), ("active", 1)] for field in result
    )


@pytest.mark.parametrize(
    ("case", "detail"),
    [
        ("cross", None),
        ("prose_only", None),
        ("missing_document", "table target org.bluetooth.characteristic.absent"),
        ("missing_table", "missing value table"),
        ("ambiguous", "ambiguous table references"),
        ("duplicate_table", "duplicate value table"),
    ],
)
def test_explicit_table_resolution_contract(
    case: str,
    detail: str | None,
    monkeypatch: MonkeyPatch,
    unit_files: FakeFileTree,
) -> None:
    target = "org.bluetooth.characteristic.target"
    table = make_value_table("Shared State")
    tables = (table, make_value_table("Shared-State")) if case == "duplicate_table" else (table,)
    source = make_characteristic(
        identifier=target,
        tables=tables,
        defined_names=("Shared State", "Prose Only"),
    )

    def read_characteristic(path: Path, *, source_path: str) -> GssCharacteristic:
        assert path.name
        assert source_path
        if case == "missing_document":
            raise OSError("missing fake source")
        return source

    monkeypatch.setattr(value_tables, "read_characteristic", read_characteristic)
    slug = {"missing_table": "absent", "prose_only": "prose_only"}.get(case, "shared_state")
    referenced = "org.bluetooth.characteristic.absent" if case == "missing_document" else target
    description = rf"Before \autoref{{sec:{referenced}/field/{slug}}}. After."
    if case == "ambiguous":
        description += rf" \autoref{{sec:{target}/field/other}}"
    raw = GssField(field="Member", type_text="uint1", size="1", description=description)
    result = _resolve_value_table(
        raw, {}, frozenset(), identifier="org.bluetooth.characteristic.example", root=unit_files.root
    )
    if case == "cross":
        assert isinstance(result, GssValueTable)
        assert result.name == "Shared State"
        assert [entry.raw for entry in result.entries] == ["0", "1"]
    elif case == "prose_only":
        assert result is None
    else:
        assert isinstance(result, Unsupported)
        assert result.rule == "named_values"
        assert detail is not None
        assert detail in result.detail
