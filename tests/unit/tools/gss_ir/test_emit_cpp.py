"""Unit tests for C-emitter orchestration and external-tool boundaries."""

from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from pytest import MonkeyPatch

from tests.unit.support.test_fakes import FakeFileTree, make_ir_document
from tools.gss_ir import emit_cpp
from tools.gss_ir.emission import formatting
from tools.gss_ir.emission.model import EmitError
from tools.gss_ir.v1 import DocumentKind, IrDocument, Provenance, encode_ir


@pytest.mark.parametrize(
    ("content", "detail"),
    [
        ("not-json", "not readable JSON"),
        ("{}", "JSON array"),
        ("[1]", "JSON array"),
    ],
)
def test_load_blacklist_rejects_invalid_input(content: str, detail: str, unit_files: FakeFileTree) -> None:
    path = unit_files.write("blacklist.json", content)

    with pytest.raises(EmitError, match=detail):
        emit_cpp._load_blacklist(path)


def test_read_documents_filters_blacklisted_paths_and_rejects_noncanonical_ir(unit_files: FakeFileTree) -> None:
    document = make_ir_document(identifier="org.bluetooth.characteristic.valid")
    unit_files.write("generated/ir/1/org.bluetooth.characteristic.valid.json", encode_ir(document).decode())
    unit_files.write("generated/ir/1/org.bluetooth.characteristic.blocked.json", encode_ir(document).decode())
    valid = emit_cpp._read_documents(unit_files.root, frozenset({"org.bluetooth.characteristic.blocked"}))

    assert [item.identifier for item in valid] == ["org.bluetooth.characteristic.valid"]


def test_characteristic_emitter_ignores_an_ad_type_document(unit_files: FakeFileTree) -> None:
    characteristic = make_ir_document(identifier="org.bluetooth.characteristic.valid")
    ad_type = IrDocument(
        schema_version=1,
        identifier="org.bluetooth.ad_type.sample_signal",
        provenance=Provenance(
            source_path="unit-test",
            source_identifier="org.bluetooth.ad_type.sample_signal",
        ),
        fields=characteristic.fields,
        kind=DocumentKind.AD_TYPE,
        ad_type=0x7E,
    )
    remainder = IrDocument(
        schema_version=1,
        identifier="org.bluetooth.service_data.environmental_sensing_service_data",
        uuid=0x181A,
        provenance=Provenance(
            source_path="unit-test",
            source_identifier="org.bluetooth.service_data.environmental_sensing_service_data",
        ),
        fields=characteristic.fields,
        kind=DocumentKind.SERVICE_DATA_REMAINDER,
    )
    descriptor = IrDocument(
        schema_version=1,
        identifier="org.bluetooth.descriptor.es_measurement",
        uuid=0x290C,
        provenance=Provenance(
            source_path="unit-test",
            source_identifier="org.bluetooth.descriptor.es_measurement",
        ),
        fields=characteristic.fields,
        kind=DocumentKind.GATT_DESCRIPTOR,
    )
    unit_files.write("generated/ir/1/org.bluetooth.characteristic.valid.json", encode_ir(characteristic).decode())
    unit_files.write("generated/ir/1/org.bluetooth.ad_type.sample_signal.json", encode_ir(ad_type).decode())
    unit_files.write(
        "generated/ir/1/org.bluetooth.service_data.environmental_sensing_service_data.json",
        encode_ir(remainder).decode(),
    )
    unit_files.write(
        "generated/ir/1/org.bluetooth.descriptor.es_measurement.json",
        encode_ir(descriptor).decode(),
    )

    documents = emit_cpp._read_documents(unit_files.root, frozenset())

    assert [item.identifier for item in documents] == ["org.bluetooth.characteristic.valid"]
    assert [item.identifier for item in emit_cpp._read_kind_documents(unit_files.root, DocumentKind.AD_TYPE)] == [
        "org.bluetooth.ad_type.sample_signal"
    ]
    assert [
        item.identifier for item in emit_cpp._read_kind_documents(unit_files.root, DocumentKind.SERVICE_DATA_REMAINDER)
    ] == ["org.bluetooth.service_data.environmental_sensing_service_data"]
    assert [
        item.identifier for item in emit_cpp._read_kind_documents(unit_files.root, DocumentKind.GATT_DESCRIPTOR)
    ] == ["org.bluetooth.descriptor.es_measurement"]

    unit_files.write("generated/ir/1/org.bluetooth.characteristic.valid.json", '{\n  "schema_version": 1}')
    with pytest.raises(EmitError, match="not canonical"):
        emit_cpp._read_documents(unit_files.root, frozenset())


def test_format_sources_reports_missing_formatter_and_process_failure(
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    style = unit_files.write("btsig/.clang-format", "")
    source = unit_files.write("generated.c", "")
    monkeypatch.setattr(formatting.shutil, "which", lambda name, path=None: None)
    with pytest.raises(EmitError, match="clang-format is required"):
        formatting.format_c_sources([source], style)

    monkeypatch.setattr(formatting.shutil, "which", lambda name, path=None: "clang-format")
    monkeypatch.setattr(
        formatting.subprocess,
        "run",
        lambda *args, **kwargs: (_ for _ in ()).throw(subprocess.CalledProcessError(1, "clang-format", stderr="bad C")),
    )
    with pytest.raises(EmitError, match="bad C"):
        formatting.format_c_sources([source], style)


def test_emit_rejects_duplicate_uuids_before_writing(
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    characteristics = unit_files.write("characteristics.json", "[]")
    documents = (
        make_ir_document(identifier="org.bluetooth.characteristic.one", uuid=1),
        make_ir_document(identifier="org.bluetooth.characteristic.two", uuid=1),
    )
    monkeypatch.setattr(emit_cpp, "_read_documents", lambda destination, blocked: documents)
    monkeypatch.setattr(emit_cpp, "_enum_names", lambda docs: ({}, frozenset()))
    monkeypatch.setattr(
        emit_cpp,
        "_layout",
        lambda document, names, shared: SimpleNamespace(uuid=document.uuid),
    )

    with pytest.raises(EmitError, match="duplicate UUID 0x0001"):
        emit_cpp.emit_characteristics(characteristics, root=unit_files.root, output_root=unit_files.root / "out")


def test_emit_removes_stale_generated_directories_and_writes_outputs(
    unit_files: FakeFileTree,
    monkeypatch: MonkeyPatch,
) -> None:
    characteristics = unit_files.write("config/characteristics.json", "[]")
    stale = unit_files.write("out/btsig/generated/stale/src/stale.c", "old")
    unit_files.write("out/btsig/generated/stale/Kconfig", "config BTSIG_CHAR_STALE\n")
    document = make_ir_document(identifier="org.bluetooth.characteristic.example", uuid=1)
    layout = SimpleNamespace(
        uuid=1,
        name="example",
        description="Example level. Further detail.",
        pascal_name="Example",
        identifier="org.bluetooth.characteristic.example",
    )
    formatted: list[Path] = []
    monkeypatch.setattr(emit_cpp, "_read_documents", lambda destination, blocked: (document,))
    monkeypatch.setattr(emit_cpp, "_enum_names", lambda docs: ({}, frozenset()))
    monkeypatch.setattr(emit_cpp, "_layout", lambda doc, names, shared: layout)
    monkeypatch.setattr(emit_cpp, "_c_header", lambda item, command: "header")
    monkeypatch.setattr(emit_cpp, "_translation_unit", lambda item, command: "source")
    monkeypatch.setattr(emit_cpp, "_shared_enum_members", lambda layouts: ())

    def capture_format(paths: list[Path], style: Path) -> None:
        formatted.extend(paths)

    monkeypatch.setattr(emit_cpp, "format_c_sources", capture_format)

    generated = emit_cpp.emit_characteristics(
        characteristics,
        root=unit_files.root,
        output_root=unit_files.root / "out",
    )

    kconfig = (
        "config BTSIG_CHAR_EXAMPLE\n"
        '\tbool "Example level. (0x0001)"\n'
        "\tdefault y if BTSIG_HOST_CATALOGUE\n"
        "\thelp\n"
        "\t  org.bluetooth.characteristic.example\n"
        "\t  UUID 0x0001. Example level.\n"
    )
    cmake_lists = (
        "btsig_sources_ifdef(CONFIG_BTSIG_CHAR_EXAMPLE btsig src/example.c)\n"
        "btsig_include_directories_ifdef(CONFIG_BTSIG_CHAR_EXAMPLE btsig PUBLIC "
        '"${CMAKE_CURRENT_SOURCE_DIR}/include")\n'
    )
    assert stale.exists() is False
    expected = {
        "btsig/generated/example/include/btsig/example.h": b"header",
        "btsig/generated/example/src/example.c": b"source",
        "btsig/generated/example/Kconfig": kconfig.encode(),
        "btsig/generated/example/CMakeLists.txt": cmake_lists.encode(),
        "btsig/generated/Kconfig": b'rsource "example/Kconfig"\n',
    }
    for path, payload in expected.items():
        assert generated[path] == payload
    registry = generated["btsig/generated/characteristic_uuids/src/characteristic_uuids.c"].decode()
    assert "0x0001" in registry
    assert "btsig_characteristic_descriptor_example" in registry
    assert "btsig_uuid_as_uuid16" in registry
    assert "static bool uuid_as_uuid16" not in registry
    assert "#if defined(CONFIG_BTSIG_CHAR_EXAMPLE)" in registry
    assert "!defined(BTSIG_HOST_AUTOCONF)" not in registry
    assert "org.bluetooth.characteristic.example" in registry
    assert set(generated) == set(expected) | {
        "btsig/generated/characteristic_uuids/include/btsig/characteristic_uuids/characteristic_uuids.h",
        "btsig/generated/characteristic_uuids/src/characteristic_uuids.c",
        "btsig/generated/characteristic_uuids/CMakeLists.txt",
    }
    prompt = generated["btsig/generated/example/Kconfig"].decode()
    assert "0x0001" in prompt
    assert "org.bluetooth.characteristic.example" in prompt
    assert formatted
    assert {path.suffix for path in formatted} <= {".c", ".h"}
