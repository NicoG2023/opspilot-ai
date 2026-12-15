import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from opspilot.api import create_app
from opspilot.application.incidents import IncidentRecord
from opspilot.application.knowledge import EvidenceChunk
from opspilot.application.reports import (
    REPORT_PROMPT_SHA256,
    REPORT_PROMPT_VERSION,
    IncidentReport,
    ReportGeneration,
    ReportGenerationError,
    ReportRequest,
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
    def __init__(
        self,
        output: IncidentReport | Exception | None = None,
        *,
        retrieved_evidence: tuple[EvidenceChunk, ...] = (),
        enable_rag: bool = False,
    ) -> None:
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
        self.closed = False
        self.retrieved_evidence = retrieved_evidence
        self.enable_rag = enable_rag

    def generate(
        self, incident: IncidentRecord, *, strategy: ReportStrategy
    ) -> ReportGeneration:
        self.calls.append((incident, strategy))
        if isinstance(self.output, Exception):
            raise self.output
        if strategy is ReportStrategy.RAG and not self.enable_rag:
            raise ReportStrategyUnavailable
        return ReportGeneration(
            report=self.output,
            provider="openai",
            model="gpt-6-luna",
            prompt_version=REPORT_PROMPT_VERSION,
            prompt_sha256=REPORT_PROMPT_SHA256,
            reasoning_effort="low",
            max_output_tokens=1024,
            store=False,
            input_tokens=100,
            output_tokens=20,
            elapsed_ms=5,
            retrieved_evidence=self.retrieved_evidence,
        )

    def close(self) -> None:
        self.closed = True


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
    assert response.headers["X-OpsPilot-Provider"] == "openai"
    assert response.headers["X-OpsPilot-Model"] == "gpt-6-luna"
    assert response.headers["X-OpsPilot-Prompt-Version"] == REPORT_PROMPT_VERSION
    assert response.headers["X-OpsPilot-Prompt-SHA256"] == REPORT_PROMPT_SHA256
    assert response.headers["X-OpsPilot-Reasoning-Effort"] == "low"
    assert response.headers["X-OpsPilot-Max-Output-Tokens"] == "1024"
    assert response.headers["X-OpsPilot-Store"] == "false"
    assert response.headers["X-OpsPilot-Input-Tokens"] == "100"
    assert response.headers["X-OpsPilot-Output-Tokens"] == "20"
    assert response.headers["X-OpsPilot-Elapsed-Ms"] == "5"


def test_report_endpoint_hides_missing_and_cross_scope_incidents() -> None:
    repository = MemoryRepository()
    generator = FakeReportGenerator()
    client = client_for(repository, generator)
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
    assert generator.calls == []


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


def test_rag_report_returns_retrieved_evidence_metadata_without_text() -> None:
    repository = MemoryRepository()
    evidence = EvidenceChunk(
        "payments-runbook", "a" * 64, "lines:7-14", "Pool saturation returns 503."
    )
    report = IncidentReport.model_validate(
        {
            "summary": "The pool may be saturated.",
            "hypotheses": [
                {
                    "statement": "The connection pool may be exhausted.",
                    "evidence": [
                        {
                            "source_id": evidence.source_id,
                            "version": evidence.version,
                            "locator": evidence.locator,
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
    generator = FakeReportGenerator(
        report, retrieved_evidence=(evidence,), enable_rag=True
    )
    client = client_for(repository, generator)

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"strategy": "rag"},
    )

    assert response.status_code == 200
    assert response.json() == report.model_dump()
    assert json.loads(response.headers["X-OpsPilot-Retrieved-Evidence"]) == [
        {
            "source_id": evidence.source_id,
            "version": evidence.version,
            "locator": evidence.locator,
        }
    ]
    assert evidence.text not in response.text


def test_report_endpoint_requires_authentication() -> None:
    repository = MemoryRepository()
    generator = FakeReportGenerator()
    client = client_for(repository, generator)

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        json={"strategy": "baseline"},
    )

    assert response.status_code == 401
    assert generator.calls == []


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


def test_report_provider_failure_is_sanitized(
    caplog: pytest.LogCaptureFixture,
) -> None:
    repository = MemoryRepository()
    generator = FakeReportGenerator(ReportGenerationError("secret-provider-detail"))
    client = client_for(repository, generator)
    correlation_id = "review-r2"

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "X-Correlation-ID": correlation_id,
        },
        json={"strategy": "baseline"},
    )

    assert response.status_code == 502
    assert "secret-provider-detail" not in response.text
    assert "secret-provider-detail" not in caplog.text
    assert correlation_id in caplog.text
    assert "error_type=ReportGenerationError" in caplog.text


def test_report_generator_is_closed_on_app_shutdown() -> None:
    repository = MemoryRepository()
    generator = FakeReportGenerator()
    client = client_for(repository, generator)

    with client:
        assert generator.closed is False

    assert generator.closed is True


def test_report_request_contract_is_in_application_layer() -> None:
    assert (
        ReportRequest.model_validate({"strategy": "baseline"}).strategy
        is ReportStrategy.BASELINE
    )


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


def test_baseline_rejects_retrieved_evidence_even_without_citations() -> None:
    repository = MemoryRepository()
    evidence = EvidenceChunk(
        "payments-runbook", "a" * 64, "lines:7-14", "Pool saturation returns 503."
    )
    generator = FakeReportGenerator(retrieved_evidence=(evidence,))
    client = client_for(repository, generator)

    response = client.post(
        f"/api/v1/incidents/{repository.record.id}/reports",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"strategy": "baseline"},
    )

    assert response.status_code == 502
    assert evidence.text not in response.text
