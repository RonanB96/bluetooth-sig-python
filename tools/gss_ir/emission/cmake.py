"""Render one characteristic directory's CMakeLists.txt."""

from __future__ import annotations

from .kconfig import _kconfig_symbol


def _characteristic_cmake(name: str) -> str:
    """Return the characteristic directory's CMakeLists body.

    Args:
        name: Generated directory name.

    Returns:
        ``btsig_sources_ifdef`` and ``btsig_include_directories_ifdef`` lines.

    Raises:
        EmitError: ``name`` is not a lowercase Kconfig suffix.
    """
    symbol = f"CONFIG_{_kconfig_symbol(name)}"
    include_dir = '"${CMAKE_CURRENT_SOURCE_DIR}/include"'
    return (
        f"btsig_sources_ifdef({symbol} btsig src/{name}.c)\n"
        f"btsig_include_directories_ifdef({symbol} btsig PUBLIC {include_dir})\n"
    )
