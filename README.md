# OpsPilot AI

OpsPilot AI is a project to help software engineers, SREs, and support teams investigate technical incidents with evidence-grounded reports. Its central goal is to rigorously evaluate whether retrieval-augmented generation (RAG) improves those reports compared with the same model answering without retrieved documents.

The planned demo uses authorized documentation and synthetic incident data. Reports will include citations, hypotheses, missing information, and recommended diagnostic steps. The system is designed to assist human investigation; it will not autonomously change production systems.

The HTTP API and investigation workflow are not implemented yet; the Python package and local PostgreSQL persistence foundation are in place. See [`docs/PROJECT_BLUEPRINT.md`](docs/PROJECT_BLUEPRINT.md) for the product specification and technical roadmap, and [`kb/mission/CHALLENGE.md`](kb/mission/CHALLENGE.md) for the mission, success criteria, and scope boundaries.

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

For integration tests, `make integration` requires the explicit test URL. It uses a separate Compose project, recreates the test service with temporary storage, checks that the database is empty before applying migrations, and removes the service, data, and project network afterward. Test migrations use the URL explicitly supplied by the integration fixture; normal Alembic commands continue to use `DATABASE_URL`:

```sh
OPSPILOT_TEST_DATABASE_URL=postgresql+psycopg://opspilot:opspilot@localhost:55432/opspilot_test make integration
```

## License

OpsPilot AI code is distributed under the [Apache License 2.0](LICENSE). Datasets, models, documentation, and other third-party materials retain their respective licenses and terms of use.
