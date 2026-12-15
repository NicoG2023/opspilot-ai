"""HTTP API for scoped incident access."""

import json
import logging
import re
import secrets
from collections.abc import Callable
from datetime import datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator
from starlette.middleware.base import RequestResponseEndpoint

from opspilot.application.incidents import IncidentRecord, IncidentRepository
from opspilot.application.reports import (
    IncidentReport,
    ReportGenerationError,
    ReportGenerator,
    ReportRequest,
    ReportStrategy,
    ReportStrategyUnavailable,
)

logger = logging.getLogger(__name__)
_CORRELATION_ID = re.compile(r"[A-Za-z0-9._-]{1,128}\Z")


class IncidentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10_000)
    service: str = Field(min_length=1, max_length=200)
    environment: str = Field(min_length=1, max_length=100)
    severity: str = Field(min_length=1, max_length=50)

    @field_validator("title", "description", "service", "environment", "severity")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value


class IncidentResponse(BaseModel):
    id: UUID
    title: str
    description: str
    service: str
    environment: str
    severity: str
    created_at: datetime

    @classmethod
    def from_record(cls, record: IncidentRecord) -> IncidentResponse:
        return cls(
            id=record.id,
            title=record.title,
            description=record.description,
            service=record.service,
            environment=record.environment,
            severity=record.severity,
            created_at=record.created_at,
        )


def create_app(
    repository: IncidentRepository,
    *,
    bearer_token: str,
    scope_id: str,
    database_ready: Callable[[], bool],
    report_generator: ReportGenerator | None = None,
) -> FastAPI:
    """Build the API around an injected repository and fixed local principal."""
    if not bearer_token or not scope_id:
        raise ValueError("bearer_token and scope_id must be configured")

    app = FastAPI()
    if report_generator is not None:
        app.router.add_event_handler("shutdown", report_generator.close)
    auth = HTTPBearer(auto_error=False)

    @app.middleware("http")
    async def correlate_requests(
        request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        supplied = request.headers.get("X-Correlation-ID", "")
        correlation_id = (
            supplied if _CORRELATION_ID.fullmatch(supplied) else str(uuid4())
        )
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        logger.info(
            "request completed correlation_id=%s method=%s path=%s status=%s",
            correlation_id,
            request.method,
            request.url.path,
            response.status_code,
        )
        return response

    @app.exception_handler(Exception)
    async def internal_error(request: Request, exc: Exception) -> JSONResponse:
        correlation_id = request.state.correlation_id
        logger.error(
            "request failed correlation_id=%s error_type=%s",
            correlation_id,
            type(exc).__name__,
        )
        return JSONResponse(
            {"detail": "Internal Server Error"},
            status_code=500,
            headers={"X-Correlation-ID": correlation_id},
        )

    def authenticated_scope(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(auth)],
    ) -> str:
        if credentials is None or not secrets.compare_digest(
            credentials.credentials.encode(), bearer_token.encode()
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid or missing bearer token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return scope_id

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready")
    def readiness(request: Request) -> JSONResponse:
        try:
            ready = database_ready()
        except Exception as exc:  # noqa: BLE001
            # Driver-specific connection failures must all fail readiness closed.
            logger.warning(
                "database readiness check failed correlation_id=%s error_type=%s",
                request.state.correlation_id,
                type(exc).__name__,
            )
            ready = False
        return JSONResponse(
            {"status": "ready" if ready else "not_ready"},
            status_code=200 if ready else 503,
        )

    @app.post("/api/v1/incidents", response_model=IncidentResponse, status_code=201)
    def create_incident(
        incident: IncidentCreate,
        authenticated_scope_id: str = Depends(authenticated_scope),
    ) -> IncidentResponse:
        record = repository.create_incident(
            **incident.model_dump(), scope_id=authenticated_scope_id
        )
        return IncidentResponse.from_record(record)

    @app.get("/api/v1/incidents/{incident_id}", response_model=IncidentResponse)
    def get_incident(
        incident_id: UUID,
        authenticated_scope_id: str = Depends(authenticated_scope),
    ) -> IncidentResponse:
        record = repository.get_incident(
            incident_id=incident_id, scope_id=authenticated_scope_id
        )
        if record is None:
            raise HTTPException(status_code=404, detail="Incident not found")
        return IncidentResponse.from_record(record)

    @app.post("/api/v1/incidents/{incident_id}/reports", response_model=IncidentReport)
    def create_report(
        incident_id: UUID,
        report_request: ReportRequest,
        request: Request,
        response: Response,
        authenticated_scope_id: str = Depends(authenticated_scope),
    ) -> IncidentReport:
        incident = repository.get_incident(
            incident_id=incident_id, scope_id=authenticated_scope_id
        )
        if incident is None:
            raise HTTPException(status_code=404, detail="Incident not found")
        if report_generator is None:
            raise HTTPException(status_code=503, detail="Report generation unavailable")

        try:
            result = report_generator.generate(
                incident, strategy=report_request.strategy
            )
        except ReportStrategyUnavailable:
            raise HTTPException(status_code=501, detail="Report strategy unavailable")
        except ReportGenerationError as exc:
            logger.warning(
                "report generation failed correlation_id=%s error_type=%s",
                request.state.correlation_id,
                type(exc.__cause__ or exc).__name__,
            )
            raise HTTPException(status_code=502, detail="Report generation failed")

        retrieved = {
            (item.source_id, item.version, item.locator)
            for item in result.retrieved_evidence
        }
        if (
            report_request.strategy is ReportStrategy.BASELINE
            and result.retrieved_evidence
        ) or any(
            (reference.source_id, reference.version, reference.locator) not in retrieved
            for hypothesis in result.report.hypotheses
            for reference in hypothesis.evidence
        ):
            raise HTTPException(status_code=502, detail="Report generation failed")
        response.headers.update(
            {
                "X-OpsPilot-Retrieved-Evidence": json.dumps(
                    [
                        {
                            "source_id": item.source_id,
                            "version": item.version,
                            "locator": item.locator,
                        }
                        for item in result.retrieved_evidence
                    ],
                    separators=(",", ":"),
                ),
                "X-OpsPilot-Embedding-Tokens": str(result.embedding_tokens),
                "X-OpsPilot-Provider": result.provider,
                "X-OpsPilot-Model": result.model,
                "X-OpsPilot-Prompt-Version": result.prompt_version,
                "X-OpsPilot-Prompt-SHA256": result.prompt_sha256,
                "X-OpsPilot-Reasoning-Effort": result.reasoning_effort,
                "X-OpsPilot-Max-Output-Tokens": str(result.max_output_tokens),
                "X-OpsPilot-Store": str(result.store).lower(),
                "X-OpsPilot-Input-Tokens": str(result.input_tokens),
                "X-OpsPilot-Output-Tokens": str(result.output_tokens),
                "X-OpsPilot-Elapsed-Ms": str(result.elapsed_ms),
            }
        )
        return result.report

    return app
