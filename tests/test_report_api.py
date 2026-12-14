from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from opspilot.api import create_app
from opspilot.application.incidents import IncidentRecord
from opspilot.application.reports import (
    IncidentReport,
    ReportGeneration,
    ReportGenerationError,
    ReportStrategy,
    ReportStrategyUnavailable,
)

TOKEN = "report-test-token"
SCOPE = "operator-a"


class MemoryRepository:
    def __init__(self) -> None:
        self.record = IncidentRecord(
            id=uuid4(),
            title="Checkout returns 503",
            description="The checkout service returns 503 after a deployment.",
            service="checkout",
            environment="staging",
            severity="high",
            scope_id=SCOPE,
            created_at=datetime.now(UTC),
        )

    def create_incident(self, **kwargs: str) -> IncidentRecord:
        raise NotImplementedError

    def get_incident(
        self, *, incident_id: UUID, scope_id: str
    ) -> IncidentRecord | None:
        if incident_id == self.record.id and scope_id == self.record.scope_id:
            return self.record
        return None


class FakeReportGenerator:
    def __init__(self, output: IncidentReport | Exception | None = None) -> None:
        self.output = (
            output
            if output is not None
            else IncidentReport.model_validate(
                {
                    "summary": "The checkout service is returning 503 after deployment.",
                    "hypotheses": [],
                    "abstained": False,
                    "missing_information": ["Recent application logs"],
                    "recommended_steps": ["Inspect recent application logs."],
                    "limitations": ["No diagnostic documents were consulted."],
                }
            )
        )
        self.calls: list[tuple[IncidentRecord, ReportStrategy]] = []

    def generate(
        self, incident: IncidentRecord, *, strategy: ReportStrategy
    ) -> ReportGeneration:
        self.calls.append((incident, strategy))
        if isinstance(self.output, Exception):
            raise self.output
        if strategy is not ReportStrategy.BASELINE:
            raise ReportStrategyUnavailable
        return ReportGeneration(self.output, "gpt-6-luna", "baseline-v1", 100, 20, 5)


def client_for(
    repository: MemoryRepository, generator: FakeReportGenerator
) -> TestClient:
    return TestClient(
        create_app(
            repository,
            bearer_token=TOKEN,
            scope_id=SCOPE,
            database_ready=lambda: True,
            report_generator=generator,
        )
    )


def test_baseline_report_is_authenticated_scoped_and_uses_no_retrieval() -> None:
    repository = MemoryRepository()
    generator = FakeReportGenerator()
    client = client_for(repository, generator)

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"strategy": "baseline"},
    )

    assert response.status_code == 200
    assert response.json() == generator.output.model_dump()
    assert generator.calls == [(repository.record, "baseline")]
    assert response.json()["hypotheses"] == []


def test_report_endpoint_hides_missing_and_cross_scope_incidents() -> None:
    repository = MemoryRepository()
    client = client_for(repository, FakeReportGenerator())
    headers = {"Authorization": f"Bearer {TOKEN}"}

    for incident_id in (uuid4(), repository.record.id):
        if incident_id == repository.record.id:
            repository.record = IncidentRecord(
                id=repository.record.id,
                title=repository.record.title,
                description=repository.record.description,
                service=repository.record.service,
                environment=repository.record.environment,
                severity=repository.record.severity,
                scope_id="operator-b",
                created_at=repository.record.created_at,
            )
        response = client.post(
            f"/api/v1/incidents/{incident_id}/reports",
            headers=headers,
            json={"strategy": "baseline"},
        )
        assert response.status_code == 404


def test_report_endpoint_rejects_unknown_strategy_without_calling_generator() -> None:
    repository = MemoryRepository()
    generator = FakeReportGenerator()
    client = client_for(repository, generator)

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"strategy": "automatic"},
    )

    assert response.status_code == 422
    assert generator.calls == []


def test_rag_strategy_is_not_silently_fallen_back_to_baseline() -> None:
    repository = MemoryRepository()
    generator = FakeReportGenerator()
    client = client_for(repository, generator)

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"strategy": "rag"},
    )

    assert response.status_code == 501
    assert generator.calls == [(repository.record, "rag")]


def test_report_endpoint_requires_authentication() -> None:
    repository = MemoryRepository()
    client = client_for(repository, FakeReportGenerator())

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        json={"strategy": "baseline"},
    )

    assert response.status_code == 401


def test_report_endpoint_stays_offline_when_no_generator_is_configured() -> None:
    repository = MemoryRepository()
    client = TestClient(
        create_app(
            repository,
            bearer_token=TOKEN,
            scope_id=SCOPE,
            database_ready=lambda: True,
        )
    )

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"strategy": "baseline"},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Report generation unavailable"}


def test_report_provider_failure_is_sanitized() -> None:
    repository = MemoryRepository()
    generator = FakeReportGenerator(ReportGenerationError("secret-provider-detail"))
    client = client_for(repository, generator)

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"strategy": "baseline"},
    )

    assert response.status_code == 502
    assert "secret-provider-detail" not in response.text


def test_baseline_rejects_model_generated_citations() -> None:
    repository = MemoryRepository()
    generator = FakeReportGenerator(
        IncidentReport.model_validate(
            {
                "summary": "A guessed root cause.",
                "hypotheses": [
                    {
                        "statement": "A connection pool is exhausted.",
                        "evidence": [
                            {
                                "source_id": "invented",
                                "version": "1",
                                "locator": "p1",
                            }
                        ],
                    }
                ],
                "abstained": False,
                "missing_information": [],
                "recommended_steps": [],
                "limitations": [],
            }
        )
    )
    client = client_for(repository, generator)

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"strategy": "baseline"},
    )

    assert response.status_code == 502
    assert "invented" not in response.text
