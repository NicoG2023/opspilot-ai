import logging
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from opspilot.api import create_app
from opspilot.application.incidents import IncidentRecord

TOKEN = "local-test-token"
SCOPE = "local-operator"


class FakeRepository:
    def __init__(self) -> None:
        self.records: dict[UUID, IncidentRecord] = {}
        self.created_scope: str | None = None

    def create_incident(
        self,
        *,
        title: str,
        description: str,
        service: str,
        environment: str,
        severity: str,
        scope_id: str,
    ) -> IncidentRecord:
        self.created_scope = scope_id
        record = IncidentRecord(
            id=uuid4(),
            title=title,
            description=description,
            service=service,
            environment=environment,
            severity=severity,
            scope_id=scope_id,
            created_at=datetime.now(UTC),
        )
        self.records[record.id] = record
        return record

    def get_incident(
        self, *, incident_id: UUID, scope_id: str
    ) -> IncidentRecord | None:
        record = self.records.get(incident_id)
        return record if record is not None and record.scope_id == scope_id else None


class FailingRepository(FakeRepository):
    def get_incident(
        self, *, incident_id: UUID, scope_id: str
    ) -> IncidentRecord | None:
        raise RuntimeError("repository details must not reach clients")


@pytest.fixture
def repository() -> FakeRepository:
    return FakeRepository()


def test_empty_auth_configuration_is_rejected(repository: FakeRepository) -> None:
    with pytest.raises(ValueError, match="must be configured"):
        create_app(
            repository,
            bearer_token="",
            scope_id=SCOPE,
            database_ready=lambda: True,
        )


@pytest.fixture
def client(repository: FakeRepository) -> TestClient:
    return TestClient(
        create_app(
            repository,
            bearer_token=TOKEN,
            scope_id=SCOPE,
            database_ready=lambda: True,
        )
    )


def test_health_is_independent_of_database_readiness(
    repository: FakeRepository, client: TestClient
) -> None:
    unready_client = TestClient(
        create_app(
            repository,
            bearer_token=TOKEN,
            scope_id=SCOPE,
            database_ready=lambda: False,
        )
    )

    assert unready_client.get("/health").status_code == 200
    assert unready_client.get("/health/ready").status_code == 503
    assert client.get("/health/ready").status_code == 200


def test_readiness_check_errors_report_not_ready(
    repository: FakeRepository, caplog: pytest.LogCaptureFixture
) -> None:
    def database_ready() -> bool:
        raise ConnectionError("database unavailable")

    client = TestClient(
        create_app(
            repository,
            bearer_token=TOKEN,
            scope_id=SCOPE,
            database_ready=database_ready,
        )
    )

    caplog.set_level(logging.WARNING)
    response = client.get(
        "/health/ready", headers={"X-Correlation-ID": "ready-check-123"}
    )

    assert response.status_code == 503
    assert "correlation_id=ready-check-123" in caplog.text
    assert "database unavailable" not in caplog.text


def test_create_and_get_incident_use_the_configured_scope(
    client: TestClient, repository: FakeRepository
) -> None:
    response = client.post(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={
            "title": "Checkout unavailable",
            "description": "The checkout service returns 503.",
            "service": "checkout",
            "environment": "staging",
            "severity": "high",
            "scope_id": "attacker-chosen-scope",
        },
    )

    assert response.status_code == 201
    assert repository.created_scope == SCOPE
    assert "scope_id" not in response.json()
    incident_id = response.json()["id"]
    fetched = client.get(
        f"/api/v1/incidents/{incident_id}",
        headers={"Authorization": f"Bearer {TOKEN}"},
    )
    assert fetched.status_code == 200
    assert fetched.json()["id"] == incident_id


@pytest.mark.parametrize(
    "authorization", [None, "Bearer wrong-token", b"Bearer caf\xe9"]
)
def test_missing_or_invalid_authentication_is_rejected(
    client: TestClient, authorization: str | bytes | None
) -> None:
    headers = {} if authorization is None else {"Authorization": authorization}
    response = client.get(
        "/api/v1/incidents/00000000-0000-0000-0000-000000000000", headers=headers
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_invalid_input_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"title": "", "description": "x"},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field", ["title", "description", "service", "environment", "severity"]
)
def test_whitespace_only_required_fields_are_rejected(
    client: TestClient, field: str
) -> None:
    payload = {
        "title": "Checkout unavailable",
        "description": "The checkout service returns 503.",
        "service": "checkout",
        "environment": "staging",
        "severity": "high",
    }
    payload[field] = " \t "

    response = client.post(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json=payload,
    )

    assert response.status_code == 422


def test_missing_or_cross_scope_incidents_are_not_found(
    client: TestClient, repository: FakeRepository
) -> None:
    record_id = uuid4()
    repository.records[record_id] = IncidentRecord(
        id=record_id,
        title="Private incident",
        description="Other scope",
        service="service",
        environment="staging",
        severity="low",
        scope_id="another-operator",
        created_at=datetime.now(UTC),
    )
    for incident_id in (uuid4(), record_id):
        response = client.get(
            f"/api/v1/incidents/{incident_id}",
            headers={"Authorization": f"Bearer {TOKEN}"},
        )
        assert response.status_code == 404


def test_correlation_id_is_returned_and_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    response = client.get("/health", headers={"X-Correlation-ID": "request-123"})

    assert response.headers["x-correlation-id"] == "request-123"
    assert "correlation_id=request-123" in caplog.text


def test_unsafe_correlation_id_is_replaced(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Correlation-ID": "bad\nvalue"})

    assert UUID(response.headers["x-correlation-id"])


def test_internal_errors_keep_correlation_id_and_hide_details(
    caplog: pytest.LogCaptureFixture,
) -> None:
    client = TestClient(
        create_app(
            FailingRepository(),
            bearer_token=TOKEN,
            scope_id=SCOPE,
            database_ready=lambda: True,
        ),
        raise_server_exceptions=False,
    )
    correlation_id = "request-for-failure"
    caplog.set_level(logging.ERROR)
    response = client.get(
        f"/api/v1/incidents/{uuid4()}",
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "X-Correlation-ID": correlation_id,
        },
    )

    assert response.status_code == 500
    assert response.headers["x-correlation-id"] == correlation_id
    assert "repository details" not in response.text
    assert f"correlation_id={correlation_id}" in caplog.text
    assert "repository details" not in caplog.text
