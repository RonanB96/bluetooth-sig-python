"""Sphinx configuration for the Bluetooth SIG C11 schema library."""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from sphinx.application import Sphinx

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts.docs_html_postprocess import apply_external_link_security  # noqa: E402

project = "Bluetooth SIG Schema Library"
project_copyright = "2025, RonanB96"
author = "RonanB96"

_version_result = subprocess.run(
    ["git", "describe", "--tags"],
    capture_output=True,
    text=True,
    check=True,
    cwd=REPOSITORY_ROOT,
)
release = _version_result.stdout.strip().lstrip("v")
version = release
build_date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

extensions = [
    "myst_parser",
    "sphinx_design",
    "sphinxcontrib.mermaid",
    "sphinx_copybutton",
]

myst_enable_extensions = ["colon_fence", "html_admonition", "linkify"]
myst_fence_as_directive = ["mermaid"]

source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
master_doc = "index"
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
templates_path = ["_templates"]

html_theme = "furo"
html_context = {
    "display_github": True,
    "github_user": "RonanB96",
    "github_repo": "bluetooth-sig-python",
    "github_version": "main",
    "conf_py_path": "/docs/source/",
}
html_theme_options = {
    "light_css_variables": {"color-brand-primary": "#2196F3", "color-brand-content": "#2196F3"},
    "dark_css_variables": {"color-brand-primary": "#64B5F6", "color-brand-content": "#64B5F6"},
    "sidebar_hide_name": False,
    "navigation_with_keys": True,
    "top_of_page_button": "edit",
    "source_repository": "https://github.com/RonanB96/bluetooth-sig-python",
    "source_branch": "main",
    "source_directory": "docs/source/",
}
html_sidebars = {
    "**": [
        "sidebar/brand.html",
        "sidebar/search.html",
        "sidebar/scroll-start.html",
        "sidebar/navigation.html",
        "sidebar/ethical-ads.html",
        "sidebar/scroll-end.html",
    ],
    "genindex": ["sidebar/brand.html", "sidebar/search.html", "sidebar/navigation.html"],
    "search": ["sidebar/brand.html", "sidebar/navigation.html"],
}
html_static_path = ["_static"]
html_css_files = ["custom.css"]

mermaid_version = "10.9.0"
mermaid_init_js = "mermaid.initialize({startOnLoad:true, theme: 'neutral'});"

parallel_read_safe = True
parallel_write_safe = True
nitpicky = False


def _run_pre_build_scripts() -> None:
    """Generate repository-derived documentation before Sphinx reads sources."""
    subprocess.run(
        [
            sys.executable,
            str(REPOSITORY_ROOT / "scripts" / "generate_char_service_list.py"),
        ],
        cwd=REPOSITORY_ROOT,
        check=True,
    )


def run_pre_build_scripts(_app: Sphinx, _config: object) -> None:
    """Run generation steps connected to Sphinx's ``config-inited`` event."""
    _run_pre_build_scripts()


def add_external_link_security(app: Sphinx, exception: Exception | None) -> None:
    """Add ``noopener noreferrer`` to external HTML links."""
    if exception is not None:
        return
    apply_external_link_security(Path(app.outdir), warn=print)


def setup(app: Sphinx) -> dict[str, bool]:
    """Register Sphinx hooks."""
    app.connect("config-inited", run_pre_build_scripts)
    app.connect("build-finished", add_external_link_security)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
