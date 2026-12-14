"""Insert the repeatable synthetic development incident."""

import os
from uuid import UUID

from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from opspilot.infrastructure.persistence.models import Incident

SEED_ID = UUID("00000000-0000-4000-8000-000000000001")


def main() -> None:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise SystemExit("DATABASE_URL is required to seed the development database")

    engine = create_engine(database_url)
    statement = (
        insert(Incident)
        .values(
            id=SEED_ID,
            title="Payment service returns HTTP 503 after deployment",
            description="Synthetic incident for local development.",
            service="payments",
            environment="development",
            severity="high",
            scope_id="local-demo",
        )
        .on_conflict_do_nothing(index_elements=[Incident.id])
    )
    with Session(engine) as session, session.begin():
        session.execute(statement)
    engine.dispose()


if __name__ == "__main__":
    main()
