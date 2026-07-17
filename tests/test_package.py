from __future__ import annotations

from packaging.version import Version

import evidence_fetcher


def test_package_imports() -> None:
    assert evidence_fetcher is not None


def test_package_exposes_version_string() -> None:
    assert isinstance(evidence_fetcher.__version__, str)
    assert evidence_fetcher.__version__


def test_package_version_is_valid() -> None:
    assert Version(evidence_fetcher.__version__).public == evidence_fetcher.__version__
