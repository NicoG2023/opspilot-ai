"""Pinned direct OpenAI adapter for baseline incident reports."""

import json
from collections.abc import Sequence
from time import perf_counter
from typing import Literal, Protocol

from openai import OpenAI
from openai.types.shared_params.reasoning import Reasoning

from opspilot.application.incidents import IncidentRecord
from opspilot.application.knowledge import EvidenceChunk
from opspilot.application.reports import (
    REPORT_INSTRUCTIONS,
    REPORT_PROMPT_SHA256,
    REPORT_PROMPT_VERSION,
    IncidentReport,
    ReportGeneration,
    ReportGenerationError,
    ReportStrategy,
    ReportStrategyUnavailable,
)

MODEL = "gpt-6-luna"
API_BASE_URL = "https://api.openai.com/v1"
REASONING_EFFORT: Literal["low"] = "low"
MAX_OUTPUT_TOKENS = 1024


class _Usage(Protocol):
    input_tokens: int
    output_tokens: int


class _ParsedResponse(Protocol):
    model: str
    output_parsed: IncidentReport | None
    usage: _Usage | None


class _Responses(Protocol):
    def parse(
        self,
        *,
        model: str,
        input: str,
        instructions: str,
        text_format: type[IncidentReport],
        reasoning: Reasoning,
        max_output_tokens: int,
        store: bool,
    ) -> _ParsedResponse: ...


class _Client(Protocol):
    responses: _Responses


class _Retriever(Protocol):
    def search_with_usage(
        self, query: str, *, scope_id: str, top_k: int
    ) -> tuple[Sequence[EvidenceChunk], int]: ...


class OpenAIReportGenerator:
    """Generate baseline reports using only the pinned OpenAI model."""

    def __init__(
        self,
        client: _Client | None = None,
        *,
        retriever: _Retriever | None = None,
        evidence_allowlist: set[tuple[str, str, str]]
        | frozenset[tuple[str, str, str]]
        | None = None,
    ) -> None:
        self._client = (
            client
            if client is not None
            else OpenAI(
                timeout=30.0,
                max_retries=0,
                base_url=API_BASE_URL,
            )
        )
        self._owns_client = client is None
        self._retriever = retriever
        self._evidence_allowlist = evidence_allowlist

    def close(self) -> None:
        close = getattr(self._client, "close", None)
        if self._owns_client and close is not None:
            close()

    def generate(
        self, incident: IncidentRecord, *, strategy: ReportStrategy
    ) -> ReportGeneration:
        retriever = self._retriever
        if strategy is ReportStrategy.RAG and retriever is None:
            raise ReportStrategyUnavailable

        started = perf_counter()
        incident_input = {
            "title": incident.title,
            "description": incident.description,
            "service": incident.service,
            "environment": incident.environment,
            "severity": incident.severity,
        }
        evidence: Sequence[EvidenceChunk] = ()
        embedding_tokens = 0
        try:
            if strategy is ReportStrategy.RAG:
                assert retriever is not None
                evidence, embedding_tokens = retriever.search_with_usage(
                    json.dumps(incident_input, ensure_ascii=False, sort_keys=True),
                    scope_id=incident.scope_id,
                    top_k=5,
                )
                if self._evidence_allowlist is not None:
                    evidence = tuple(
                        item
                        for item in evidence
                        if (item.source_id, item.version, item.locator)
                        in self._evidence_allowlist
                    )
            model_input: dict[str, object] = dict(incident_input)
            if strategy is ReportStrategy.RAG:
                model_input["evidence"] = [
                    {
                        "source_id": item.source_id,
                        "version": item.version,
                        "locator": item.locator,
                        "text": item.text,
                    }
                    for item in evidence
                ]
            response = self._client.responses.parse(
                model=MODEL,
                instructions=REPORT_INSTRUCTIONS,
                input=json.dumps(
                    model_input,
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                text_format=IncidentReport,
                reasoning={"effort": REASONING_EFFORT},
                max_output_tokens=MAX_OUTPUT_TOKENS,
                store=False,
            )
        except Exception as exc:
            raise ReportGenerationError from exc

        if response.model != MODEL:
            raise ReportGenerationError
        report = response.output_parsed
        usage = response.usage
        if report is None or usage is None:
            raise ReportGenerationError
        available = {(item.source_id, item.version, item.locator) for item in evidence}
        if any(
            (reference.source_id, reference.version, reference.locator) not in available
            for hypothesis in report.hypotheses
            for reference in hypothesis.evidence
        ):
            raise ReportGenerationError

        return ReportGeneration(
            report=report,
            provider="openai",
            model=MODEL,
            prompt_version=REPORT_PROMPT_VERSION,
            prompt_sha256=REPORT_PROMPT_SHA256,
            reasoning_effort=REASONING_EFFORT,
            max_output_tokens=MAX_OUTPUT_TOKENS,
            store=False,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            elapsed_ms=round((perf_counter() - started) * 1000),
            retrieved_evidence=tuple(evidence),
            embedding_tokens=embedding_tokens,
        )
