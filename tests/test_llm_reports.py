import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from opspilot.application.incidents import IncidentRecord
from opspilot.application.reports import (
    IncidentReport,
    ReportGenerationError,
    ReportStrategy,
    ReportStrategyUnavailable,
)
from opspilot.infrastructure import llm


class FakeResponses:
    def __init__(self, output: IncidentReport | None = None) -> None:
        self.output = output or IncidentReport.model_validate(
            {
                "summary": "The service is returning 503.",
                "hypotheses": [],
                "abstained": True,
                "missing_information": ["Application logs"],
                "recommended_steps": ["Inspect application logs."],
                "limitations": ["No evidence was retrieved."],
            }
        )
        self.calls: list[dict[str, object]] = []
        self.error: Exception | None = None
        self.include_usage = True

    def parse(self, **kwargs: object) -> object:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        usage = SimpleNamespace(input_tokens=120, output_tokens=35)
        return SimpleNamespace(
            output_parsed=self.output,
            usage=usage if self.include_usage else None,
        )


def incident() -> IncidentRecord:
    from datetime import UTC, datetime
    from uuid import uuid4

    return IncidentRecord(
        id=uuid4(),
        title="Checkout returns 503",
        description="The checkout service returns 503 after deployment.",
        service="checkout",
        environment="staging",
        severity="high",
        scope_id="private-scope",
        created_at=datetime.now(UTC),
    )


def test_baseline_uses_pinned_model_and_only_incident_context() -> None:
    responses = FakeResponses()
    generator = llm.OpenAIReportGenerator(SimpleNamespace(responses=responses))
    record = incident()

    result = generator.generate(record, strategy=ReportStrategy.BASELINE)

    assert result.report.abstained is True
    assert result.model == "gpt-6-luna"
    assert result.prompt_version == "baseline-v1"
    assert result.input_tokens == 120
    assert result.output_tokens == 35
    call = responses.calls[0]
    assert call["model"] == "gpt-6-luna"
    assert call["text_format"] is IncidentReport
    assert json.loads(str(call["input"])) == {
        "title": record.title,
        "description": record.description,
        "service": record.service,
        "environment": record.environment,
        "severity": record.severity,
    }
    assert "private-scope" not in str(call["input"])


def test_rag_is_not_silently_replaced_with_baseline() -> None:
    responses = FakeResponses()
    generator = llm.OpenAIReportGenerator(SimpleNamespace(responses=responses))

    with pytest.raises(ReportStrategyUnavailable):
        generator.generate(incident(), strategy=ReportStrategy.RAG)

    assert responses.calls == []


@pytest.mark.parametrize(
    "failure", [TimeoutError("timed out"), ValueError("bad output")]
)
def test_provider_and_parse_failures_are_wrapped_without_leaking_details(
    failure: Exception,
) -> None:
    responses = FakeResponses()
    responses.error = failure
    generator = llm.OpenAIReportGenerator(SimpleNamespace(responses=responses))

    with pytest.raises(ReportGenerationError) as caught:
        generator.generate(incident(), strategy=ReportStrategy.BASELINE)

    assert caught.value.__cause__ is failure
    assert len(responses.calls) == 1


def test_missing_structured_output_or_usage_is_rejected() -> None:
    responses = FakeResponses()
    responses.output = None
    responses.include_usage = False
    generator = llm.OpenAIReportGenerator(SimpleNamespace(responses=responses))

    with pytest.raises(ReportGenerationError):
        generator.generate(incident(), strategy=ReportStrategy.BASELINE)


def test_baseline_rejects_generated_evidence_references() -> None:
    report = IncidentReport.model_validate(
        {
            "summary": "A guessed root cause.",
            "hypotheses": [
                {
                    "statement": "The pool is exhausted.",
                    "evidence": [
                        {"source_id": "made-up", "version": "1", "locator": "p1"}
                    ],
                }
            ],
            "abstained": False,
            "missing_information": [],
            "recommended_steps": [],
            "limitations": [],
        }
    )
    responses = FakeResponses(report)
    generator = llm.OpenAIReportGenerator(SimpleNamespace(responses=responses))

    with pytest.raises(ReportGenerationError):
        generator.generate(incident(), strategy=ReportStrategy.BASELINE)


def test_report_contract_rejects_blank_summary_and_citation_fields() -> None:
    with pytest.raises(ValidationError):
        IncidentReport.model_validate(
            {
                "summary": "  ",
                "hypotheses": [],
                "abstained": True,
                "missing_information": [],
                "recommended_steps": [],
                "limitations": [],
            }
        )

    with pytest.raises(ValidationError):
        IncidentReport.model_validate(
            {
                "summary": "Evidence is missing.",
                "hypotheses": [
                    {
                        "statement": "A hypothesis.",
                        "evidence": [
                            {"source_id": "  ", "version": "1", "locator": "p1"}
                        ],
                    }
                ],
                "abstained": True,
                "missing_information": [],
                "recommended_steps": [],
                "limitations": [],
            }
        )


def test_openai_client_has_a_fixed_timeout_and_disables_retries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, object]] = []

    def fake_openai(**kwargs: object) -> object:
        calls.append(kwargs)
        return SimpleNamespace(responses=FakeResponses())

    monkeypatch.setattr(llm, "OpenAI", fake_openai)
    llm.OpenAIReportGenerator()

    assert calls == [{"timeout": 30.0, "max_retries": 0}]
