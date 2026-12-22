"""Write each emission module's characteristic artefacts and format the C sources.

Naming, layout, C, Kconfig, and CMake text are owned by the ``emission`` units.
The command entry point and ``emit_characteristics`` remain in this module.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from tools.gss_ir.emission.advertising import _ad_registry_header, _ad_registry_source, _ad_root_cmake, _ad_unit_cmake
from tools.gss_ir.emission.assigned_numbers import emit_assigned_numbers
from tools.gss_ir.emission.characteristic_uuids import emit_characteristic_uuids
from tools.gss_ir.emission.cmake import _characteristic_cmake
from tools.gss_ir.emission.enumerations import _shared_enum_header, _shared_enum_members, _shared_enum_source
from tools.gss_ir.emission.formatting import format_c_sources
from tools.gss_ir.emission.gatt_descriptors import emit_descriptors
from tools.gss_ir.emission.header import _c_header
from tools.gss_ir.emission.kconfig import _characteristic_kconfig, _kconfig_index
from tools.gss_ir.emission.layout import _layout
from tools.gss_ir.emission.model import EmitError
from tools.gss_ir.emission.names import _enum_names
from tools.gss_ir.emission.schema_tables import _translation_unit, concern_data_octets, wire_domain
from tools.gss_ir.emission.service_data import emit_service_data
from tools.gss_ir.emission.service_membership import emit_service_membership
from tools.gss_ir.v1 import IR_VERSION, DocumentKind, IrContractError, IrDocument, decode_ir

__all__ = ["EmitError", "concern_data_octets", "emit_characteristics", "main", "repository_root", "wire_domain"]

_FORMATTED_SUFFIXES = {".c", ".h"}
# Generated trees owned by emit_advertising, emit_assigned_numbers, and emit_service_membership.
_SEPARATELY_EMITTED = frozenset(
    {"ad", "assigned_numbers", "characteristic_uuids", "descriptors", "service_data", "service_membership"}
)


def repository_root() -> Path:
    """Return the repository root that contains this file.

    Returns:
        Absolute repository path.
    """
    return Path(__file__).resolve().parents[2]


def _load_blacklist(path: Path) -> frozenset[str]:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise EmitError(f"blacklist is not readable JSON: {error}") from error
    if not isinstance(loaded, list) or not all(isinstance(item, str) for item in loaded):
        raise EmitError("blacklist must be a JSON array of identifiers")
    return frozenset(loaded)


def _read_documents(destination: Path, blocked: frozenset[str]) -> tuple[IrDocument, ...]:
    directory = destination / f"generated/ir/{IR_VERSION}"
    documents: list[IrDocument] = []
    for path in sorted(directory.glob("*.json")):
        if path.stem in blocked:
            continue
        try:
            data = path.read_bytes()
        except OSError as error:
            raise EmitError(f"missing IR for {path.stem}: {error}") from error
        try:
            document = decode_ir(data, require_canonical=True)
        except IrContractError as error:
            raise EmitError(f"IR for {path.stem} is not canonical schema version {IR_VERSION}: {error}") from error
        if document.kind is not DocumentKind.CHARACTERISTIC:
            continue
        if document.identifier in blocked:
            continue
        documents.append(document)
    if not documents:
        raise EmitError("no generated IR to emit")
    versions = {document.schema_version for document in documents}
    if versions != {IR_VERSION}:
        raise EmitError("IR schema version does not match this emitter")
    return tuple(documents)


def _read_kind_documents(destination: Path, kind: DocumentKind) -> tuple[IrDocument, ...]:
    directory = destination / f"generated/ir/{IR_VERSION}"
    documents: list[IrDocument] = []
    if not directory.is_dir():
        return ()
    for path in sorted(directory.glob("*.json")):
        data = path.read_bytes()
        try:
            document = decode_ir(data, require_canonical=True)
        except IrContractError as error:
            raise EmitError(f"IR for {path.stem} is not canonical schema version {IR_VERSION}: {error}") from error
        if document.kind is kind:
            documents.append(document)
    return tuple(documents)


def _read_ad_documents(destination: Path) -> tuple[IrDocument, ...]:
    return _read_kind_documents(destination, DocumentKind.AD_TYPE)


def emit_characteristics(
    characteristics_path: Path,
    *,
    root: Path | None = None,
    output_root: Path | None = None,
) -> dict[str, bytes]:
    """Emit one C characteristic API per generated IR document.

    Args:
        characteristics_path: JSON array of characteristic identifiers to skip.
        root: Repository root used to form the generator command.
        output_root: Directory that contains ``generated/ir`` and receives ``btsig/generated``.

    Returns:
        Output path relative to ``output_root`` mapped to file bytes.
        ``.c`` and ``.h`` sources are formatted with clang-format 18 from the ``tools``
        dependency group and ``btsig/.clang-format``.

    Raises:
        EmitError: If IR is missing, two characteristics share a UUID, a name is
            not a Kconfig symbol suffix, or formatting fails.
    """
    repo = repository_root() if root is None else root
    destination = repo if output_root is None else output_root
    documents = _read_documents(destination, _load_blacklist(characteristics_path))
    enum_names, shared_enums = _enum_names(documents)
    layouts = tuple(_layout(document, enum_names, shared_enums) for document in documents)
    seen: set[int] = set()
    for item in layouts:
        assert item.uuid is not None
        if item.uuid in seen:
            raise EmitError(f"duplicate UUID 0x{item.uuid:04X}")
        seen.add(item.uuid)
    relative_list = characteristics_path.resolve().relative_to(repo.resolve()).as_posix()
    command = f"python -m tools.gss_ir.emit_cpp {relative_list}"
    files: dict[str, str] = {}
    names: list[str] = []
    for item in layouts:
        root_dir = f"btsig/generated/{item.name}"
        files[f"{root_dir}/include/btsig/{item.name}.h"] = _c_header(item, command)
        files[f"{root_dir}/src/{item.name}.c"] = _translation_unit(item, command)
        files[f"{root_dir}/Kconfig"] = _characteristic_kconfig(item)
        files[f"{root_dir}/CMakeLists.txt"] = _characteristic_cmake(item.name)
        names.append(item.name)
    files["btsig/generated/Kconfig"] = _kconfig_index(names)
    shared_members = _shared_enum_members(layouts)
    if shared_members:
        header = "btsig/generated/enumerations/include/btsig/enumerations.h"
        source = "btsig/generated/enumerations/src/enumerations.c"
        files[header] = _shared_enum_header(shared_members, command)
        files[source] = _shared_enum_source(shared_members, command)
        files["btsig/generated/enumerations/CMakeLists.txt"] = (
            'target_sources(btsig PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src/enumerations.c")\n'
            'target_include_directories(btsig PUBLIC "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>")\n'
        )
    files.update(emit_characteristic_uuids(layouts, command=command))
    encoded = {path: text.encode("utf-8") for path, text in files.items()}
    generated_root = destination / "btsig/generated"
    if generated_root.is_dir():
        for stale_directory in generated_root.iterdir():
            if stale_directory.is_dir() and stale_directory.name not in _SEPARATELY_EMITTED:
                shutil.rmtree(stale_directory)
    written: list[Path] = []
    for relative, payload in encoded.items():
        output = destination / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(payload)
        written.append(output)
    sources = [path for path in written if path.suffix in _FORMATTED_SUFFIXES]
    if sources:
        format_c_sources(sources, repo / "btsig" / ".clang-format")
    return {relative: path.read_bytes() for relative, path in zip(encoded, written, strict=True)}


def emit_advertising(
    *,
    root: Path | None = None,
    output_root: Path | None = None,
) -> dict[str, bytes]:
    """Emit normalised AD codecs under the separate ``btsig/generated/ad`` tree.

    Args:
        root: Repository root used for the generated command comment and formatting style.
        output_root: Directory that contains canonical IR and receives C sources.

    Returns:
        Output path relative to ``output_root`` mapped to written bytes.

    Raises:
        EmitError: If documents duplicate an AD type value or formatting fails.
    """
    repo = repository_root() if root is None else root
    destination = repo if output_root is None else output_root
    documents = _read_ad_documents(destination)
    generated_root = destination / "btsig/generated/ad"
    if generated_root.is_dir():
        shutil.rmtree(generated_root)
    if not documents:
        return {}
    enum_names, shared_enums = _enum_names(documents)
    layouts = tuple(_layout(document, enum_names, shared_enums) for document in documents)
    seen: set[int] = set()
    for item in layouts:
        assert item.ad_type is not None
        if item.ad_type in seen:
            raise EmitError(f"duplicate AD type 0x{item.ad_type:02X}")
        seen.add(item.ad_type)
    command = "python -m tools.gss_ir.emit_cpp tools/gss_ir/characteristics.json"
    files: dict[str, str] = {}
    for item in layouts:
        root_dir = f"btsig/generated/ad/{item.name}"
        files[f"{root_dir}/include/btsig/ad/{item.name}.h"] = _c_header(item, command)
        files[f"{root_dir}/src/{item.name}.c"] = _translation_unit(item, command)
        files[f"{root_dir}/CMakeLists.txt"] = _ad_unit_cmake(item.name)
    files["btsig/generated/ad/CMakeLists.txt"] = _ad_root_cmake(layouts)
    files["btsig/generated/ad/include/btsig/ad/ad_types.h"] = _ad_registry_header(command, layouts)
    files["btsig/generated/ad/src/ad_types.c"] = _ad_registry_source(layouts, command)
    encoded = {path: text.encode("utf-8") for path, text in files.items()}
    written: list[Path] = []
    for relative, payload in encoded.items():
        output = destination / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(payload)
        written.append(output)
    sources = [path for path in written if path.suffix in _FORMATTED_SUFFIXES]
    if sources:
        format_c_sources(sources, repo / "btsig" / ".clang-format")
    return {relative: path.read_bytes() for relative, path in zip(encoded, written, strict=True)}


def main(argv: list[str] | None = None) -> int:
    """Emit every generated characteristic outside the blacklist.

    Args:
        argv: Command arguments, excluding the program name.

    Returns:
        Process status, ``0`` on success and ``1`` on an emit error.
    """
    parser = argparse.ArgumentParser(
        description="Emit C sources for every generated characteristic outside the blacklist."
    )
    parser.add_argument("characteristics", type=Path, help="JSON array of identifiers to skip")
    args = parser.parse_args(argv)
    try:
        repo = repository_root()
        command = f"python -m tools.gss_ir.emit_cpp {args.characteristics}"
        emit_characteristics(args.characteristics)
        emit_advertising()
        emit_assigned_numbers(root=repo, output_root=repo, command=command)
        emit_service_membership(root=repo, output_root=repo, command=command)
        emit_service_data(
            documents=_read_kind_documents(repo, DocumentKind.SERVICE_DATA_REMAINDER),
            root=repo,
            output_root=repo,
            command=command,
        )
        emit_descriptors(
            documents=_read_kind_documents(repo, DocumentKind.GATT_DESCRIPTOR),
            root=repo,
            output_root=repo,
            command=command,
        )
    except EmitError as error:
        print(error.detail)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
