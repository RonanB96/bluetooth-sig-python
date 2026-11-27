"""Reusable synthetic files and GSS IR values."""

from __future__ import annotations

from pathlib import Path

from tools.gss_ir.sources.gss import GssCharacteristic, GssField, GssNamedValue, GssValueTable
from tools.gss_ir.v1 import IrDocument, Provenance, ScalarField, WireType


class FakeFileTree:
    """Write synthetic inputs beneath one pytest-owned temporary directory."""

    def __init__(self, root: Path) -> None:
        """Initialise the fake rooted at one temporary directory."""
        self.root = root

    def write(self, relative: str | Path, content: str) -> Path:
        """Write one UTF-8 synthetic file and return its path."""
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path


def make_scalar_field(name: str = "sample_value") -> ScalarField:
    """Return a simple integer field for IR unit fixtures."""
    return ScalarField(name=name, wire_type=WireType.UINT8, minimum=0, maximum=10)


def make_ir_document(
    *,
    identifier: str = "org.bluetooth.characteristic.contract_fixture",
    uuid: int = 1,
    fields: tuple[ScalarField, ...] | None = None,
) -> IrDocument:
    """Return an IR document with independently specified fields."""
    return IrDocument(
        schema_version=1,
        identifier=identifier,
        uuid=uuid,
        provenance=Provenance(source_path="unit-test", source_identifier=identifier),
        fields=(make_scalar_field(),) if fields is None else fields,
    )


def make_value_table(name: str = "State") -> GssValueTable:
    """Return a two-code ordinary value table."""
    return GssValueTable(
        name=name,
        entries=(
            GssNamedValue(kind="value", raw="0", description="Idle"),
            GssNamedValue(kind="value", raw="1", description="Active"),
        ),
    )


def make_packed_value_table(
    group: str = "Mode\n0b000 = Idle\n0b010 = Active\n0b101 = Complete\n6-7 = RFU",
) -> GssValueTable:
    """Return a packed table with one flag and one grouped field."""
    return GssValueTable(
        name="Word",
        entries=(
            GssNamedValue(kind="bit", raw="0", description="Enabled"),
            GssNamedValue(kind="bit", raw="1-3", description=group),
            GssNamedValue(kind="bit", raw="4-7", description="RFU"),
        ),
    )


def make_characteristic(
    *,
    identifier: str = "org.bluetooth.characteristic.target",
    tables: tuple[GssValueTable, ...] = (),
    defined_names: tuple[str, ...] = (),
) -> GssCharacteristic:
    """Return one synthetic raw GSS characteristic."""
    return GssCharacteristic(
        identifier=identifier,
        name="Target",
        description="Synthetic target.",
        fields=(GssField(field="Shared State", type_text="uint8", size="1", description=""),),
        source_path=f"bluetooth_sig/gss/{identifier}.yaml",
        value_tables=tables,
        defined_names=defined_names,
    )
