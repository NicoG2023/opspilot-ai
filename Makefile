.PHONY: check format integration integration-isolation

check:
	uv sync --locked
	uv run --locked ruff format --check .
	uv run --locked ruff check .
	uv run --locked mypy
	MYPYPATH=src uv run --locked mypy evaluations/runner.py evaluations/run_frozen.py
	uv run --locked pytest -m "not integration"
	uv build

integration:
	@set -eu; \
		project=opspilot-integration-$$$$; \
		trap 'docker compose --project-name "$$project" --profile integration down --volumes --remove-orphans' EXIT; \
		printf 'Integration project: %s\n' "$$project"; \
		docker compose --project-name "$$project" --profile integration up --detach --wait test-db; \
		endpoint=$$(docker compose --project-name "$$project" --profile integration port test-db 5432); \
		port=$${endpoint##*:}; \
		OPSPILOT_TEST_DATABASE_URL="postgresql+psycopg://opspilot:opspilot@127.0.0.1:$$port/opspilot_test" uv run --locked pytest -m integration

integration-isolation:
	uv run --locked python scripts/check_integration_isolation.py

format:
	uv run --locked ruff format .
