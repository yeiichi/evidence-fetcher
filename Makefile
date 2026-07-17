.PHONY: help install sync test lint format typecheck check build docs docs-clean clean

help:
	@printf "Available targets:\n"
	@printf "  install     Install dependencies with uv\n"
	@printf "  sync        Sync the uv environment\n"
	@printf "  test        Run tests\n"
	@printf "  lint        Run Ruff checks\n"
	@printf "  format      Format with Ruff\n"
	@printf "  typecheck   Run mypy\n"
	@printf "  check       Run tests, linting, type checking, and build validation\n"
	@printf "  build       Build wheel and sdist\n"
	@printf "  docs        Build Sphinx docs into docs/built/\n"
	@printf "  docs-clean  Remove built documentation\n"
	@printf "  clean       Remove generated local artifacts\n"

install: sync

sync:
	uv sync

test:
	uv run pytest

lint:
	uv run ruff check .

format:
	uv run ruff format .

typecheck:
	uv run mypy src

check: test lint typecheck build

build:
	uv build

docs:
	uv run sphinx-build -b html docs/source docs/built

docs-clean:
	rm -rf docs/built

clean: docs-clean
	rm -rf .coverage .mypy_cache .pytest_cache .ruff_cache dist htmlcov
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type f -name '*.py[co]' -delete
