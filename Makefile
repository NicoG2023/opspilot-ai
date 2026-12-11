.PHONY: check format

check:
	uv sync --locked
	uv run --locked ruff format --check .
	uv run --locked ruff check .
	uv run --locked mypy
	uv run --locked pytest
	uv build

format:
	uv run --locked ruff format .
