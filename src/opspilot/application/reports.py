"""Shared incident report contract and generation port."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, ConfigDict, field_validator

from opspilot.application.incidents import IncidentRecord


class ReportStrategy(StrEnum):
    BASELINE = "baseline"
    RAG = "rag"


class ReportRequest(BaseModel):
    strategy: ReportStrategy


class EvidenceReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    version: str
    locator: str

    @field_validator("source_id", "version", "locator")
    @classmethod
    def reject_blank_reference(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("evidence reference fields must not be blank")
        return value


class ReportHypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    statement: str
    evidence: list[EvidenceReference]

    @field_validator("statement")
    @classmethod
    def reject_blank_statement(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("statement must not be blank")
        return value


class IncidentReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str
    hypotheses: list[ReportHypothesis]
    abstained: bool
    missing_information: list[str]
    recommended_steps: list[str]
    limitations: list[str]

    @field_validator("summary")
    @classmethod
    def reject_blank_summary(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("summary must not be blank")
        return value


@dataclass(frozen=True, slots=True)
class ReportGeneration:
    report: IncidentReport
    provider: str
    model: str
    prompt_version: str
    prompt_sha256: str
    reasoning_effort: str
    max_output_tokens: int
    input_tokens: int
    output_tokens: int
    elapsed_ms: int


class ReportGenerator(Protocol):
    def generate(
        self, incident: IncidentRecord, *, strategy: ReportStrategy
    ) -> ReportGeneration: ...

    def close(self) -> None: ...


class ReportGenerationError(Exception):
    """A provider response could not safely produce an incident report."""


class ReportStrategyUnavailable(Exception):
    """The requested report strategy has not been implemented."""
