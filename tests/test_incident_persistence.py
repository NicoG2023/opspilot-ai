import os
from datetime import timedelta
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select

from opspilot.infrastructure.persistence.incidents import SqlAlchemyIncidentRepository
from opspilot.infrastructure.persistence.models import Incident
from opspilot.infrastructure.persistence.seed import SEED_ID
from opspilot.infrastructure.persistence.seed import main as seed_database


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
