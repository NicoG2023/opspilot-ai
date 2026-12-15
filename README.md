# OpsPilot AI

OpsPilot AI is a project to help software engineers, SREs, and support teams investigate technical incidents with evidence-grounded reports. Its central goal is to rigorously evaluate whether retrieval-augmented generation (RAG) improves those reports compared with the same model answering without retrieved documents.

The planned demo uses authorized documentation and synthetic incident data. Reports will include citations, hypotheses, missing information, and recommended diagnostic steps. The system is designed to assist human investigation; it will not autonomously change production systems.

The local HTTP API, PostgreSQL persistence, baseline/RAG report endpoints, and frozen evaluation harness are implemented. The real frozen comparison has not been run; real provider calls require separate owner approval of the current cost estimate. See [`evaluations/README.md`](evaluations/README.md) for its gates, [`docs/PROJECT_BLUEPRINT.md`](docs/PROJECT_BLUEPRINT.md) for the product specification and technical roadmap, and [`kb/mission/CHALLENGE.md`](kb/mission/CHALLENGE.md) for the mission, success criteria, and scope boundaries.

## Development

The Python project targets Python 3.14 and uses `uv` and GNU Make. From the repository root, run `make check` to synchronize the locked environment, check formatting and lint, check types, run tests, and build the package. Run `make format` to apply Ruff formatting.

### Local PostgreSQL

Start the persistent development database and wait until it is ready:

```sh
docker compose up --detach --wait db
```

Apply the schema and add the repeatable synthetic incident:

```sh
export DATABASE_URL=postgresql+psycopg://opspilot:opspilot@localhost:5432/opspilot
uv run --locked alembic upgrade head
uv run --locked python -m opspilot.infrastructure.persistence.seed
```

### Local API

Start PostgreSQL, apply the schema, configure the local bearer token and scope,
then launch the API on loopback:

```sh
docker compose up --detach --wait db
export DATABASE_URL=postgresql+psycopg://opspilot:opspilot@127.0.0.1:5432/opspilot
uv run --locked alembic upgrade head
export OPSPILOT_API_TOKEN=local-development-token
export OPSPILOT_SCOPE_ID=local-operator
uv run --locked uvicorn opspilot.server:app --host 127.0.0.1 --port 8000
```

The server requires all three environment variables. Check liveness at
`http://127.0.0.1:8000/health` and database readiness at
`http://127.0.0.1:8000/health/ready`. Send the configured token as a bearer
token when creating or retrieving incidents.

Create an incident and copy its `id` from the JSON response:

```sh
curl --include http://127.0.0.1:8000/api/v1/incidents \
  --header "Authorization: Bearer $OPSPILOT_API_TOKEN" \
  --header "Content-Type: application/json" \
  --data '{"title":"Checkout unavailable","description":"The checkout service returns 503.","service":"checkout","environment":"staging","severity":"high"}'
```

Use that `id` to retrieve the incident:

```sh
export INCIDENT_ID='paste-id-from-create-response'
curl --include "http://127.0.0.1:8000/api/v1/incidents/$INCIDENT_ID" \
  --header "Authorization: Bearer $OPSPILOT_API_TOKEN"
```

### Baseline incident report

The local server remains offline for report generation unless `OPENAI_API_KEY`
is configured. The baseline endpoint sends the stored incident fields to the
pinned OpenAI GPT-6 Luna model and returns a structured report without
retrieved evidence:

```sh
curl --include "http://127.0.0.1:8000/api/v1/incidents/$INCIDENT_ID/reports" \
  --header "Authorization: Bearer $OPSPILOT_API_TOKEN" \
  --header "Content-Type: application/json" \
  --data '{"strategy":"baseline"}'
```

This request uses the paid OpenAI API. Approve a cost estimate before making
real requests. Tests and CI inject a fake provider and never call the API.

For integration tests, run `make integration`. It starts a disposable PostgreSQL service in an invocation-specific Compose project, assigns it an available loopback port, provides the generated `OPSPILOT_TEST_DATABASE_URL` to the test process, and cleans up that project's resources afterward. The integration fixture checks that the database is empty before applying migrations. Running the suite directly requires `OPSPILOT_TEST_DATABASE_URL` and fails closed without it; it never falls back to `DATABASE_URL`:

```sh
make integration
```

## License

OpsPilot AI code is distributed under the [Apache License 2.0](LICENSE). Datasets, models, documentation, and other third-party materials retain their respective licenses and terms of use.
