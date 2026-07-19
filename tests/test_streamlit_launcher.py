from __future__ import annotations

import sys
from pathlib import Path

from evidence_fetcher.streamlit_launcher import _app_path, _streamlit_command


def test_streamlit_launcher_resolves_app_path() -> None:
    app_path = _app_path()

    assert app_path.name == "streamlit_app.py"
    assert app_path.exists()


def test_streamlit_launcher_forwards_streamlit_args() -> None:
    command = _streamlit_command(
        Path("/tmp/app.py"),
        ["--server.headless", "true"],
    )

    assert command == [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "/tmp/app.py",
        "--server.headless",
        "true",
    ]
