.PHONY: check format integration

check:
	uv sync --locked
	uv run --locked ruff format --check .
	uv run --locked ruff check .
	uv run --locked mypy
	uv run --locked pytest -m "not integration"
	uv build

integration:
	uv run --locked pytest -m integration

format:
	uv run --locked ruff format .
