"""Sphinx configuration for the reliwise documentation site."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import reliwise  # noqa: E402

project = "reliwise"
author = "Marcos de Paula"
copyright = "2026, Marcos de Paula"
release = reliwise.__version__
version = release

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.mathjax",
    "sphinx.ext.viewcode",
]
source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build"]
myst_enable_extensions = ["colon_fence", "dollarmath"]
myst_heading_anchors = 3
# The Markdown guides also live on GitHub, where they link to ../README.md and
# to source files; those links have no target inside the site.
suppress_warnings = ["myst.xref_missing"]

# `name` in a docstring renders as code, as on GitHub.
default_role = "code"
autodoc_member_order = "bysource"
autodoc_typehints = "description"

html_theme = "sphinx_rtd_theme"
html_title = f"reliwise {release}"
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_logo = "_static/mark.svg"
html_favicon = "_static/mark.svg"
html_theme_options = {
    "collapse_navigation": False,
    "navigation_depth": 3,
    "style_nav_header_background": "#0e3d7e",
}
html_context = {
    "display_github": True,
    "github_user": "marcospaula",
    "github_repo": "reliwise",
    "github_version": "main",
    "conf_py_path": "/docs/",
}
