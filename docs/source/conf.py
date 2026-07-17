from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

project = "evidence-fetcher"
author = "Eiichi YAMAMOTO"
copyright = "2026, Eiichi YAMAMOTO"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

autosummary_generate = True
html_theme = "furo"
html_title = "evidence-fetcher"
exclude_patterns = []
