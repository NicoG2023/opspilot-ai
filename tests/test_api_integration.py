import os
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from opspilot.api import create_app
from opspilot.infrastructure.persistence.incidents import SqlAlchemyIncidentRepository


@pytest.mark.integration
def test_incident_api_creates_and_retrieves_from_postgres(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    database_url = os.environ["OPSPILOT_TEST_DATABASE_URL"]
    engine = create_engine(database_url)

    def database_ready() -> bool:
        with engine.connect() as connection:
            return connection.execute(text("SELECT 1")).scalar_one() == 1

    app = create_app(
        incident_repository,
        bearer_token="integration-test-token",
        scope_id="integration-operator",
        database_ready=database_ready,
    )

    try:
        with TestClient(app) as client:
            headers = {"Authorization": "Bearer integration-test-token"}
            created = client.post(
                "/api/v1/incidents",
                headers=headers,
                json={
                    "title": "HTTP integration outage",
                    "description": "Created through the API against PostgreSQL.",
                    "service": "payments",
                    "environment": "test",
                    "severity": "high",
                },
            )
            assert created.status_code == 201

            fetched = client.get(
                f"/api/v1/incidents/{created.json()['id']}", headers=headers
            )
            assert fetched.status_code == 200
            assert fetched.json()["title"] == "HTTP integration outage"
            assert client.get("/health/ready").status_code == 200
    finally:
        engine.dispose()


@pytest.mark.integration
def test_incident_cleanup_removes_rows(
    incident_repository: SqlAlchemyIncidentRepository,
    clean_incidents: Callable[[], None],
) -> None:
    incident_repository.create_incident(
        title="Cleanup check",
        description="The cleanup integration test inserts this row itself.",
        service="test",
        environment="test",
        severity="low",
        scope_id="integration-test",
    )
    clean_incidents()

    engine = create_engine(os.environ["OPSPILOT_TEST_DATABASE_URL"])
    try:
        with engine.connect() as connection:
            count = connection.execute(
                text("SELECT count(*) FROM incidents")
            ).scalar_one()
        assert count == 0
    finally:
        engine.dispose()
