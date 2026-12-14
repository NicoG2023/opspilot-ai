"""Local ASGI entrypoint for the incident API."""

import os

from opspilot.api import create_app
from opspilot.infrastructure.llm import OpenAIReportGenerator
from opspilot.infrastructure.persistence.incidents import SqlAlchemyIncidentRepository


def _required_setting(name: str) -> str:
    value = os.environ.get(name)
    if value is None or not value.strip():
        raise RuntimeError(f"{name} is required to run the local API")
    return value


database_url = _required_setting("DATABASE_URL")
bearer_token = _required_setting("OPSPILOT_API_TOKEN")
scope_id = _required_setting("OPSPILOT_SCOPE_ID")
repository = SqlAlchemyIncidentRepository(database_url)
report_generator = (
    OpenAIReportGenerator() if os.environ.get("OPENAI_API_KEY", "").strip() else None
)
app = create_app(
    repository,
    bearer_token=bearer_token,
    scope_id=scope_id,
    database_ready=repository.is_ready,
    report_generator=report_generator,
)
app.router.add_event_handler("shutdown", repository.dispose)
