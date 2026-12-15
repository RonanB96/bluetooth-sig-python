"""Advertising-data documents normalise to an AD type identity."""

from __future__ import annotations

import json

from pytest import MonkeyPatch

from tests.unit.support.test_fakes import FakeFileTree
from tools.gss_ir import generate
from tools.gss_ir.normalise.ad import AD_TYPE_ASSIGNED_RULE, normalise_ad_path
from tools.gss_ir.normalise.result import Unsupported
from tools.gss_ir.v1 import DocumentKind, decode_ir


def _prepare(unit_files: FakeFileTree) -> None:
    unit_files.write("bluetooth_sig/assigned_numbers/uuids/characteristic_uuids.yaml", "uuids: []\n")
    unit_files.write("bluetooth_sig/assigned_numbers/uuids/units.yaml", "uuids: []\n")
    unit_files.write(
        "bluetooth_sig/assigned_numbers/core/ad_types.yaml",
        """
ad_types:
  - value: 0x7E
    name: Sample Signal
    reference: Abstract
""",
    )


def _document(name: str, *, value: str = "0x7E", title: str = "Sample Signal") -> str:
    return "\n".join(
        (
            "ad_type:",
            f"  identifier: org.bluetooth.ad_type.{name}",
            f"  name: {title}",
            f"  value: {value}",
            "  description: Sample.",
            "  structure:",
            "    - field: Flag",
            "      type: uint8",
            '      size: "1"',
            "      description: Sample.",
        )
    )


def test_ad_type_normalises_to_its_assigned_value(unit_files: FakeFileTree) -> None:
    _prepare(unit_files)
    path = unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.sample_signal.yaml",
        _document("sample_signal"),
    )

    document = normalise_ad_path(path, root=unit_files.root)

    assert not isinstance(document, Unsupported)
    assert document.kind is DocumentKind.AD_TYPE
    assert document.ad_type == 0x7E
    assert document.uuid is None
    assert document.identifier == "org.bluetooth.ad_type.sample_signal"
    assert document.fields[0].name == "flag"


def test_unknown_ad_type_value_is_unsupported(unit_files: FakeFileTree) -> None:
    _prepare(unit_files)
    path = unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.sample_signal.yaml",
        _document("sample_signal", value="0x7F"),
    )

    result = normalise_ad_path(path, root=unit_files.root)

    assert isinstance(result, Unsupported)
    assert result.rule == AD_TYPE_ASSIGNED_RULE
    assert "0x7F" in result.detail


def test_mismatched_ad_type_name_is_unsupported(unit_files: FakeFileTree) -> None:
    _prepare(unit_files)
    path = unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.sample_signal.yaml",
        _document("sample_signal", title="Other Signal"),
    )

    result = normalise_ad_path(path, root=unit_files.root)

    assert isinstance(result, Unsupported)
    assert result.rule == AD_TYPE_ASSIGNED_RULE
    assert "Other Signal" in result.detail


def test_generation_records_ad_type_failures_and_continues(
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    _prepare(unit_files)
    unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.sample_signal.yaml",
        _document("sample_signal"),
    )
    unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.unknown_signal.yaml",
        _document("unknown_signal", value="0x7F"),
    )
    unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.other_signal.yaml",
        _document("other_signal", title="Other Signal"),
    )
    blacklist = unit_files.write("blacklist.json", "[]")
    monkeypatch.setattr(generate, "_sig_commit", lambda _root: "test-commit")
    monkeypatch.setattr(generate, "warn_handwritten_gss_overlaps", lambda _root: None)

    generated = generate.generate_characteristics(blacklist, root=unit_files.root, output_root=unit_files.root / "out")

    relative = "generated/ir/1/org.bluetooth.ad_type.sample_signal.json"
    document = decode_ir(generated[relative])
    assert document.kind is DocumentKind.AD_TYPE
    assert document.ad_type == 0x7E
    errors = json.loads(generated["generated/errors.json"])
    recorded = {item["identifier"]: item["rule"] for item in errors}
    assert recorded["org.bluetooth.ad_type.unknown_signal"] == AD_TYPE_ASSIGNED_RULE
    assert recorded["org.bluetooth.ad_type.other_signal"] == AD_TYPE_ASSIGNED_RULE
    listed = json.loads(generated["generated/classification.json"])
    assert listed["supported"] == ["org.bluetooth.ad_type.sample_signal"]
    manifest = json.loads(generated["generated/MANIFEST.json"])
    assert [item["path"] for item in manifest["files"]] == [relative]


def test_generation_records_malformed_ad_documents_and_continues(
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    _prepare(unit_files)
    unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.sample_signal.yaml",
        _document("sample_signal"),
    )
    unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.malformed_signal.yaml",
        "ad_type:\n  identifier: org.bluetooth.ad_type.malformed_signal\n",
    )
    blacklist = unit_files.write("blacklist.json", "[]")
    monkeypatch.setattr(generate, "_sig_commit", lambda _root: "test-commit")
    monkeypatch.setattr(generate, "warn_handwritten_gss_overlaps", lambda _root: None)

    generated = generate.generate_characteristics(blacklist, root=unit_files.root, output_root=unit_files.root / "out")

    errors = json.loads(generated["generated/errors.json"])
    assert errors == [
        {
            "identifier": "org.bluetooth.ad_type.malformed_signal",
            "source_path": "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.malformed_signal.yaml",
            "rule": "gss_reader",
            "detail": ("tools/gss_ir/ad_supplement/org.bluetooth.ad_type.malformed_signal.yaml has no structure"),
        }
    ]
    listed = json.loads(generated["generated/classification.json"])
    assert listed["supported"] == ["org.bluetooth.ad_type.sample_signal"]


def test_generation_rejects_an_ambiguous_duplicate_ad_value(
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    _prepare(unit_files)
    unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.sample_signal.yaml",
        _document("sample_signal"),
    )
    unit_files.write(
        "tools/gss_ir/ad_supplement/org.bluetooth.ad_type.other_signal.yaml",
        _document("other_signal"),
    )
    blacklist = unit_files.write("blacklist.json", "[]")
    monkeypatch.setattr(generate, "_sig_commit", lambda _root: "test-commit")
    monkeypatch.setattr(generate, "warn_handwritten_gss_overlaps", lambda _root: None)

    generated = generate.generate_characteristics(blacklist, root=unit_files.root, output_root=unit_files.root / "out")

    errors = json.loads(generated["generated/errors.json"])
    assert errors[0]["rule"] == AD_TYPE_ASSIGNED_RULE
    assert errors[0]["detail"] == ("duplicate AD type 0x7E also used by org.bluetooth.ad_type.other_signal")
    listed = json.loads(generated["generated/classification.json"])
    assert listed["supported"] == ["org.bluetooth.ad_type.other_signal"]
