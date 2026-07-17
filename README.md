# evidence-fetcher

`evidence-fetcher` is an interactive evidence-search and relevance-feedback experiment.

The eventual core workflow will use `search-smith` to search for candidate evidence and refine follow-up queries from user feedback. This initial scaffold does not yet implement the search workflow, Streamlit application, or query-refinement algorithm.

## Installation

Install the core package:

```bash
pip install evidence-fetcher
```

The future UI extra is reserved for the Streamlit interface:

```bash
pip install "evidence-fetcher[ui]"
```

The UI extra currently reserves the dependency only; no Streamlit app is included yet.

## Development

This project uses `uv` for environment and dependency management.

```bash
uv sync
uv run pytest
uv run ruff check .
uv run mypy src
uv build
uv run sphinx-build -b html docs/source docs/built
```

Common shortcuts are available through `make`:

```bash
make check
make docs
make clean
```

## Documentation

Documentation is built with Sphinx and Furo from `docs/source/` into `docs/built/`. Read the Docs should build the documentation through its normal repository integration.

## Releases

Releases are managed with Python Semantic Release and Conventional Commits. The GitHub Actions release workflow is intended to create the release commit, tag, GitHub release, wheel, sdist, and PyPI publication through trusted publishing.
