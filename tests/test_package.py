from __future__ import annotations

import tomllib

from packaging.version import Version

import evidence_fetcher


def test_package_imports() -> None:
    assert evidence_fetcher is not None


def test_package_exposes_version_string() -> None:
    assert isinstance(evidence_fetcher.__version__, str)
    assert evidence_fetcher.__version__


def test_package_version_is_valid() -> None:
    assert Version(evidence_fetcher.__version__).public == evidence_fetcher.__version__


def test_package_does_not_add_runtime_dependencies() -> None:
    with open("pyproject.toml", "rb") as pyproject:
        metadata = tomllib.load(pyproject)

    assert metadata["project"]["dependencies"] == []
