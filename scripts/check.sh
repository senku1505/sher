#!/bin/sh
# Everything CI checks for the API and data. Run from anywhere.
set -e
cd "$(dirname "$0")/../api"
uv run ruff format --check --config pyproject.toml . ../tests ../scripts
uv run ruff check --config pyproject.toml . ../tests ../scripts
uv run mypy . ../scripts
uv run pytest -q -c pyproject.toml ../tests
uv run python ../tests/accuracy.py
