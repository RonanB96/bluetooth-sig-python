"""Load a Kconfig tree and write ``.config`` plus a C autoconf header.

``source`` paths are resolved against ``srctree`` by Kconfiglib. An existing
``.config`` is the base. Each fragment is merged afterwards and can override it.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

import kconfiglib

__all__ = ["main"]

# Kconfiglib reads this lowercase name. See Kconfig.srctree in kconfiglib.py.
_SRCTREE = "srctree"


def _apply(root: Path, srctree: Path, config_path: Path, header_path: Path, fragments: Sequence[Path]) -> None:
    """Load ``root`` and write the configuration outputs.

    Args:
        root: Top-level Kconfig file.
        srctree: Directory that ``source`` paths are relative to.
        config_path: ``.config`` to load when it already exists, then rewrite.
        header_path: C header written by ``write_autoconf``.
        fragments: Extra ``.config`` fragments merged with ``replace=False``.

    Raises:
        OSError: A Kconfig or configuration file cannot be read or written.
        kconfiglib.KconfigError: The Kconfig tree is invalid.
    """
    previous_srctree = os.environ.get(_SRCTREE)
    os.environ[_SRCTREE] = str(srctree)
    try:
        kconfig = kconfiglib.Kconfig(str(root))
        if config_path.is_file():
            kconfig.load_config(str(config_path))
        # Merging is expected to override symbols from the base .config.
        kconfig.warn_assign_override = False
        kconfig.warn_assign_redun = False
        for fragment in fragments:
            kconfig.load_config(str(fragment), replace=False)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        header_path.parent.mkdir(parents=True, exist_ok=True)
        kconfig.write_config(str(config_path))
        kconfig.write_autoconf(str(header_path))
    finally:
        if previous_srctree is None:
            os.environ.pop(_SRCTREE, None)
        else:
            os.environ[_SRCTREE] = previous_srctree


def main(argv: Sequence[str] | None = None) -> int:
    """Write ``.config`` and an autoconf header for one Kconfig tree.

    Args:
        argv: Command arguments, excluding the program name. Order is the root
            Kconfig, ``srctree``, output ``.config``, output header, then any
            configuration fragments.

    Returns:
        Process status, ``0`` on success and ``1`` when Kconfiglib fails.
    """
    parser = argparse.ArgumentParser(description="Write .config and autoconf.h from a Kconfig tree.")
    parser.add_argument("root", type=Path, help="Top-level Kconfig file")
    parser.add_argument("srctree", type=Path, help="Directory source paths are relative to")
    parser.add_argument("config", type=Path, help="Output .config path")
    parser.add_argument("header", type=Path, help="Output autoconf header path")
    parser.add_argument("fragments", nargs="*", type=Path, help="Fragments merged after .config")
    args = parser.parse_args(argv)
    try:
        _apply(args.root, args.srctree, args.config, args.header, args.fragments)
    except (OSError, kconfiglib.KconfigError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
