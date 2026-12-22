"""Import boundaries for the build-time tools."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

_CONTRACT = ("tools.gss_ir", "tools.gss_ir.v1")
_SOURCES = ("tools.gss_ir.sources",)
_NORMALISER = ("tools.gss_ir.v1", "tools.gss_ir.sources", "tools.gss_ir.normalise")
_ASSIGNED_NUMBERS = ("tools.gss_ir.v1", "tools.gss_ir.sources", "tools.gss_ir.assigned_numbers")
_SERVICE_MEMBERSHIP = ("tools.gss_ir.v1", "tools.gss_ir.sources", "tools.gss_ir.service_membership")
_SERVICE_DATA = (
    "tools.gss_ir.v1",
    "tools.gss_ir.sources",
    "tools.gss_ir.normalise",
    "tools.gss_ir.service_data",
)
_DESCRIPTORS = (
    "tools.gss_ir.v1",
    "tools.gss_ir.sources",
    "tools.gss_ir.normalise",
    "tools.gss_ir.descriptors",
)
_GENERATOR = (
    "tools.gss_ir",
    "tools.gss_ir.v1",
    "tools.gss_ir.normalise",
    "tools.gss_ir.sources",
    "tools.gss_ir.service_data",
    "tools.gss_ir.descriptors",
)
_EMITTER = (
    "tools.gss_ir",
    "tools.gss_ir.v1",
    "tools.gss_ir.assigned_numbers",
    "tools.gss_ir.service_membership",
)
_KCONFIG = ("kconfiglib",)
_ROLE_PREFIXES = {
    "sources": _SOURCES,
    "normaliser": _NORMALISER,
    "assigned_numbers": _ASSIGNED_NUMBERS,
    "service_membership": _SERVICE_MEMBERSHIP,
    "service_data": _SERVICE_DATA,
    "descriptors": _DESCRIPTORS,
    "generator": _GENERATOR,
    "emitter": _EMITTER,
    "kconfig": _KCONFIG,
}
_ROLE_EXTERNAL = {
    "sources": ("yaml",),
    "contract": ("msgspec",),
    "assigned_numbers": ("msgspec",),
    "service_membership": ("msgspec",),
    "service_data": ("msgspec",),
    "descriptors": ("msgspec",),
}


def _module_name(path: Path) -> tuple[str, bool]:
    relative = path.relative_to(ROOT).with_suffix("")
    parts = relative.parts
    is_package = parts[-1] == "__init__"
    if is_package:
        parts = parts[:-1]
    return ".".join(parts), is_package


def _role(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    prefixes = (
        ("/sources/", "sources"),
        ("/normalise/", "normaliser"),
        ("tools/gss_ir/assigned_numbers/", "assigned_numbers"),
        ("tools/gss_ir/service_membership/", "service_membership"),
        ("tools/gss_ir/service_data/", "service_data"),
        ("tools/gss_ir/descriptors/", "descriptors"),
        ("tools/gss_ir/emission/", "emitter"),
        ("tools/kconfig/", "kconfig"),
    )
    if relative in {"tools/gss_ir/v1.py", "tools/gss_ir/__init__.py"}:
        return "contract"
    if relative.endswith("/generate.py") or relative.endswith("/enum_types.py"):
        return "generator"
    if relative.endswith("/emit_cpp.py"):
        return "emitter"
    if relative == "tools/__init__.py":
        return "tools"
    for marker, role in prefixes:
        if marker in relative or relative.startswith(marker):
            return role
    return "unknown"


def _imported(module: str, is_package: bool, node: ast.AST) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if not isinstance(node, ast.ImportFrom):
        return []
    if node.level == 0:
        return [node.module or ""]
    base_parts = module.split(".") if is_package else module.split(".")[:-1]
    if node.level > 1:
        base_parts = base_parts[: 1 - node.level]
    if node.module:
        base_parts.extend(node.module.split("."))
    return [".".join(base_parts)]


def _allowed(role: str, imported: str) -> bool:
    top = imported.split(".", 1)[0]
    if imported == "bluetooth_sig" or imported.startswith("bluetooth_sig."):
        return False
    if top in sys.stdlib_module_names:
        return True
    if top in _ROLE_EXTERNAL.get(role, ()) or (imported in _CONTRACT and role == "contract"):
        return True
    return _under(imported, _ROLE_PREFIXES.get(role, ()))


def _under(imported: str, prefixes: tuple[str, ...]) -> bool:
    return any(imported == prefix or imported.startswith(f"{prefix}.") for prefix in prefixes)


def test_python_roles_follow_the_import_table() -> None:
    violations: list[str] = []
    for path in sorted((ROOT / "tools").rglob("*.py")):
        role = _role(path)
        module, is_package = _module_name(path)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            for imported in _imported(module, is_package, node):
                if imported and not _allowed(role, imported):
                    violations.append(f"{path.relative_to(ROOT)} ({role}) imports {imported}")
    assert violations == []
