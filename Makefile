.PHONY: check format integration

check:
	uv sync --locked
	uv run --locked ruff format --check .
	uv run --locked ruff check .
	uv run --locked mypy
	uv run --locked pytest -m "not integration"
	uv build

integration:
	@test -n "$$OPSPILOT_TEST_DATABASE_URL" || { echo "OPSPILOT_TEST_DATABASE_URL is required" >&2; exit 1; }
	@trap 'docker compose --project-name opspilot-integration --profile integration down --volumes --remove-orphans' EXIT; \
		docker compose --project-name opspilot-integration --profile integration up --detach --wait --force-recreate test-db && \
		uv run --locked pytest -m integration

format:
	uv run --locked ruff format .
