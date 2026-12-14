import os
from collections.abc import Iterator
from datetime import timedelta
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select, text

from opspilot.infrastructure.persistence.incidents import SqlAlchemyIncidentRepository
from opspilot.infrastructure.persistence.models import Incident
from opspilot.infrastructure.persistence.seed import SEED_ID
from opspilot.infrastructure.persistence.seed import main as seed_database


@pytest.fixture(scope="module")
def incident_repository() -> Iterator[SqlAlchemyIncidentRepository]:
    database_url = os.environ.get("OPSPILOT_TEST_DATABASE_URL")
    if not database_url:
        pytest.fail(
            "OPSPILOT_TEST_DATABASE_URL is required; start the disposable "
            "Compose test-db service and set its URL"
        )

    engine = create_engine(database_url)
    with engine.connect() as connection:
        tables = (
            connection.execute(
                text(
                    "SELECT tablename FROM pg_tables "
                    "WHERE schemaname = 'public' ORDER BY tablename"
                )
            )
            .scalars()
            .all()
        )
    engine.dispose()
    if tables:
        pytest.fail(
            "OPSPILOT_TEST_DATABASE_URL must point to a fresh empty database; "
            f"found tables: {', '.join(tables)}"
        )

    config = Config("alembic.ini")
    config.attributes["database_url"] = database_url
    old_database_url = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = "postgresql+psycopg://unused:unused@127.0.0.1:1/decoy"
    try:
        command.upgrade(config, "head")
    finally:
        if old_database_url is None:
            os.environ.pop("DATABASE_URL")
        else:
            os.environ["DATABASE_URL"] = old_database_url
    yield SqlAlchemyIncidentRepository(database_url)


@pytest.mark.integration
def test_incident_repository_persists_and_scopes_reads(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    created = incident_repository.create_incident(
        title="Synthetic outage",
        description="A test incident.",
        service="payments",
        environment="test",
        severity="high",
        scope_id="team-a",
    )

    assert (
        incident_repository.get_incident(incident_id=created.id, scope_id="team-a")
        == created
    )
    assert (
        incident_repository.get_incident(incident_id=created.id, scope_id="team-b")
        is None
    )
    assert (
        incident_repository.get_incident(incident_id=uuid4(), scope_id="team-a") is None
    )
    assert created.created_at.tzinfo is not None
    assert created.created_at.utcoffset() == timedelta(0)


@pytest.mark.integration
def test_seed_is_repeatable(
    incident_repository: SqlAlchemyIncidentRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", os.environ["OPSPILOT_TEST_DATABASE_URL"])

    seed_database()
    seed_database()

    assert (
        incident_repository.get_incident(incident_id=SEED_ID, scope_id="local-demo")
        is not None
    )
    engine = create_engine(os.environ["OPSPILOT_TEST_DATABASE_URL"])
    with engine.connect() as connection:
        seed_count = connection.scalar(
            select(func.count())
            .select_from(Incident)
            .where(
                Incident.title == "Payment service returns HTTP 503 after deployment",
                Incident.scope_id == "local-demo",
            )
        )
    engine.dispose()
    assert seed_count == 1


@pytest.mark.usefixtures("incident_repository")
@pytest.mark.integration
def test_alembic_cli_uses_database_url_over_test_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", os.environ["OPSPILOT_TEST_DATABASE_URL"])
    monkeypatch.setenv(
        "OPSPILOT_TEST_DATABASE_URL",
        "postgresql+psycopg://unused:unused@127.0.0.1:1/decoy",
    )

    config = Config("alembic.ini")
    config.set_main_option(
        "sqlalchemy.url",
        "postgresql+psycopg://unused:unused@127.0.0.1:1/ini-decoy",
    )
    command.upgrade(config, "head")
