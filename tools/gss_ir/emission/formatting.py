"""Format generated C headers and translation units."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .model import EmitError


def format_c_sources(paths: list[Path], style_file: Path) -> None:
    """Format generated C sources with the btsig clang-format configuration."""
    formatter = shutil.which("clang-format-18")
    if formatter is None:
        raise EmitError("clang-format-18 is required to format generated sources")
    if not style_file.is_file():
        raise EmitError(f"clang-format style is missing: {style_file}")
    try:
        subprocess.run(
            [formatter, f"--style=file:{style_file}", "-i", *[str(path) for path in paths]],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        detail = str(error)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            detail = error.stderr.strip()
        raise EmitError(f"clang-format failed: {detail}") from error
