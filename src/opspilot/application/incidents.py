"""Shared incident application contract for the API and persistence layers."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class IncidentRecord:
    """An incident returned by the repository; ``created_at`` is UTC-aware."""

    id: UUID
    title: str
    description: str
    service: str
    environment: str
    severity: str
    scope_id: str
    created_at: datetime


class IncidentRepository(Protocol):
    """Synchronous persistence contract for scoped incident access."""

    def create_incident(
        self,
        *,
        title: str,
        description: str,
        service: str,
        environment: str,
        severity: str,
        scope_id: str,
    ) -> IncidentRecord: ...

    def get_incident(
        self, *, incident_id: UUID, scope_id: str
    ) -> IncidentRecord | None: ...
