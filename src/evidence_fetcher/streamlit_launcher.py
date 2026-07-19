"""Console launcher for the optional Streamlit UI."""

from __future__ import annotations

import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path


def main() -> int:
    """Launch the Streamlit app module with the current Python interpreter."""
    app_path = _app_path()
    return subprocess.call(_streamlit_command(app_path, sys.argv[1:]))  # noqa: S603


def _streamlit_command(app_path: Path, args: list[str]) -> list[str]:
    return [sys.executable, "-m", "streamlit", "run", str(app_path), *args]


def _app_path() -> Path:
    spec = find_spec("evidence_fetcher.streamlit_app")
    if spec is None or spec.origin is None:
        raise RuntimeError("could not locate evidence_fetcher.streamlit_app")
    return Path(spec.origin)
