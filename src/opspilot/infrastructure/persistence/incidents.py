"""PostgreSQL implementation of the incident repository contract."""

from uuid import UUID, uuid4

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from opspilot.application.incidents import IncidentRecord, IncidentRepository
from opspilot.infrastructure.persistence.models import Incident


def _record(incident: Incident) -> IncidentRecord:
    return IncidentRecord(
        id=incident.id,
        title=incident.title,
        description=incident.description,
        service=incident.service,
        environment=incident.environment,
        severity=incident.severity,
        scope_id=incident.scope_id,
        created_at=incident.created_at,
    )


class SqlAlchemyIncidentRepository(IncidentRepository):
    """Persist incidents in the PostgreSQL database at ``database_url``."""

    def __init__(self, database_url: str) -> None:
        self._engine = create_engine(database_url)

    def dispose(self) -> None:
        self._engine.dispose()

    def is_ready(self) -> bool:
        with self._engine.connect() as connection:
            return bool(connection.execute(text("SELECT 1")).scalar_one() == 1)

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
        incident = Incident(
            id=uuid4(),
            title=title,
            description=description,
            service=service,
            environment=environment,
            severity=severity,
            scope_id=scope_id,
        )
        with Session(self._engine) as session, session.begin():
            session.add(incident)
            session.flush()
            return _record(incident)

    def get_incident(
        self, *, incident_id: UUID, scope_id: str
    ) -> IncidentRecord | None:
        with Session(self._engine) as session:
            incident = session.scalar(
                select(Incident).where(
                    Incident.id == incident_id, Incident.scope_id == scope_id
                )
            )
            return _record(incident) if incident is not None else None
