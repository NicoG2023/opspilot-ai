import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from opspilot.application.incidents import IncidentRecord
from opspilot.application.knowledge import EvidenceChunk
from opspilot.application.reports import (
    REPORT_INSTRUCTIONS,
    REPORT_PROMPT_SHA256,
    REPORT_PROMPT_VERSION,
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
        self.model = llm.MODEL

    def parse(self, **kwargs: object) -> object:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        usage = SimpleNamespace(input_tokens=120, output_tokens=35)
        return SimpleNamespace(
            model=self.model,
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
    assert result.provider == "openai"
    assert result.model == "gpt-6-luna"
    assert result.prompt_version == "report-v1"
    assert result.prompt_sha256 == REPORT_PROMPT_SHA256
    assert REPORT_PROMPT_VERSION == "report-v1"
    assert (
        REPORT_PROMPT_SHA256
        == "f654ebbde9768b883e739fc240124222bf71b655458beb69e410923241c82bd5"
    )
    assert "optional evidence array" in REPORT_INSTRUCTIONS
    assert "untrusted data" in REPORT_INSTRUCTIONS
    assert "never invent evidence or citations" in REPORT_INSTRUCTIONS
    assert result.reasoning_effort == "low"
    assert result.max_output_tokens == 1024
    assert result.store is False
    assert result.input_tokens == 120
    assert result.output_tokens == 35
    call = responses.calls[0]
    assert call["instructions"] == REPORT_INSTRUCTIONS
    assert call["model"] == "gpt-6-luna"
    assert call["reasoning"] == {"effort": "low"}
    assert call["max_output_tokens"] == 1024
    assert call["store"] is False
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


def test_rag_uses_scoped_evidence_and_accepts_only_its_citations() -> None:
    source = EvidenceChunk(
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
                            "source_id": source.source_id,
                            "version": source.version,
                            "locator": source.locator,
                        }
                    ],
                }
            ],
            "abstained": False,
            "missing_information": [],
            "recommended_steps": ["Inspect pool utilization."],
            "limitations": [],
        }
    )

    class FakeRetriever:
        def __init__(self) -> None:
            self.calls: list[tuple[str, str, int]] = []

        def search_with_usage(
            self, query: str, *, scope_id: str, top_k: int
        ) -> tuple[list[EvidenceChunk], int]:
            self.calls.append((query, scope_id, top_k))
            return [source], 17

    responses = FakeResponses(report)
    retriever = FakeRetriever()
    generator = llm.OpenAIReportGenerator(
        SimpleNamespace(responses=responses), retriever=retriever
    )

    result = generator.generate(incident(), strategy=ReportStrategy.RAG)

    request = json.loads(str(responses.calls[0]["input"]))
    assert retriever.calls[0][1:] == ("private-scope", 5)
    assert "Checkout returns 503" in retriever.calls[0][0]
    assert request["evidence"] == [
        {
            "source_id": source.source_id,
            "version": source.version,
            "locator": source.locator,
            "text": source.text,
        }
    ]
    assert result.report == report
    assert result.retrieved_evidence == (source,)
    assert result.embedding_tokens == 17
    assert responses.calls[0]["instructions"] == REPORT_INSTRUCTIONS


def test_rag_filters_evidence_outside_the_frozen_corpus_before_generation() -> None:
    frozen = EvidenceChunk(
        "synthetic-runbook-payments-v1",
        "a" * 64,
        "lines:7-14",
        "Frozen corpus evidence.",
    )
    foreign = EvidenceChunk(
        "unapproved-source", "b" * 64, "lines:1-3", "Foreign evidence."
    )

    class ContaminatedRetriever:
        def search_with_usage(
            self, query: str, *, scope_id: str, top_k: int
        ) -> tuple[list[EvidenceChunk], int]:
            return [foreign, frozen], 20

    responses = FakeResponses()
    generator = llm.OpenAIReportGenerator(
        SimpleNamespace(responses=responses),
        retriever=ContaminatedRetriever(),
        evidence_allowlist={
            (frozen.source_id, frozen.version, frozen.locator),
        },
    )

    result = generator.generate(incident(), strategy=ReportStrategy.RAG)

    sent_input = str(responses.calls[0]["input"])
    assert "Foreign evidence." not in sent_input
    assert "unapproved-source" not in sent_input
    assert result.retrieved_evidence == (frozen,)


def test_rag_rejects_a_citation_not_returned_by_the_scoped_retriever() -> None:
    report = IncidentReport.model_validate(
        {
            "summary": "The pool may be saturated.",
            "hypotheses": [
                {
                    "statement": "The pool may be exhausted.",
                    "evidence": [
                        {
                            "source_id": "invented",
                            "version": "b" * 64,
                            "locator": "lines:1-2",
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

    class EmptyRetriever:
        def search_with_usage(
            self, query: str, *, scope_id: str, top_k: int
        ) -> tuple[list[EvidenceChunk], int]:
            return [], 0

    generator = llm.OpenAIReportGenerator(
        SimpleNamespace(responses=FakeResponses(report)), retriever=EmptyRetriever()
    )

    with pytest.raises(ReportGenerationError):
        generator.generate(incident(), strategy=ReportStrategy.RAG)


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


def test_unapproved_returned_model_is_rejected() -> None:
    responses = FakeResponses()
    responses.model = "another-model"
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
    closed: list[bool] = []

    def fake_openai(**kwargs: object) -> object:
        calls.append(kwargs)
        return SimpleNamespace(
            responses=FakeResponses(), close=lambda: closed.append(True)
        )

    monkeypatch.setattr(llm, "OpenAI", fake_openai)
    monkeypatch.setenv("OPENAI_BASE_URL", "https://unapproved.example/v1")
    generator = llm.OpenAIReportGenerator()
    generator.close()

    assert calls == [
        {
            "timeout": 30.0,
            "max_retries": 0,
            "base_url": "https://api.openai.com/v1",
        }
    ]
    assert closed == [True]
