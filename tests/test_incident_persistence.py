import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config

from opspilot.infrastructure.persistence.incidents import SqlAlchemyIncidentRepository
from opspilot.infrastructure.persistence.seed import SEED_ID
from opspilot.infrastructure.persistence.seed import main as seed_database


@pytest.fixture
def incident_repository() -> Iterator[SqlAlchemyIncidentRepository]:
    database_url = os.environ.get("OPSPILOT_TEST_DATABASE_URL")
    if not database_url:
        pytest.fail(
            "OPSPILOT_TEST_DATABASE_URL is required; start the disposable "
            "Compose test-db service and set its URL"
        )

    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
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
