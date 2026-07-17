evidence-fetcher
================

``evidence-fetcher`` is an interactive evidence-search and relevance-feedback experiment.

The eventual core workflow will use ``search-smith`` to retrieve candidate evidence and refine future searches from user feedback. This scaffold only establishes the package, documentation, testing, and release infrastructure.

Installation
------------

Install the core package:

.. code-block:: console

   pip install evidence-fetcher

The future Streamlit UI extra is reserved:

.. code-block:: console

   pip install "evidence-fetcher[ui]"

The extra currently reserves the dependency; the Streamlit application is not implemented yet.

Usage
-----

The package can be imported, but the evidence-search workflow and query-refinement algorithm are intentionally not implemented in this initial scaffold.

.. code-block:: python

   import evidence_fetcher

   print(evidence_fetcher.__version__)

Development
-----------

Create or update the local development environment:

.. code-block:: console

   uv sync

Run the common checks:

.. code-block:: console

   uv run pytest
   uv run ruff check .
   uv run mypy src
   uv build

Build documentation into ``docs/built/``:

.. code-block:: console

   uv run sphinx-build -b html docs/source docs/built

The same commands are available through the top-level ``Makefile``:

.. code-block:: console

   make check
   make docs

API reference
-------------

.. toctree::
   :maxdepth: 2

   api
