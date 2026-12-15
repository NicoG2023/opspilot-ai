"""Local ASGI entrypoint for the incident API."""

import os
from typing import Any, cast

from openai import OpenAI

from opspilot.api import create_app
from opspilot.infrastructure.knowledge.embeddings import OpenAIEmbeddingProvider
from opspilot.infrastructure.knowledge.retrieval import LocalRetriever
from opspilot.infrastructure.llm import API_BASE_URL, OpenAIReportGenerator
from opspilot.infrastructure.persistence.incidents import SqlAlchemyIncidentRepository
from opspilot.infrastructure.persistence.knowledge import SqlAlchemyKnowledgeRepository


def _required_setting(name: str) -> str:
    value = os.environ.get(name)
    if value is None or not value.strip():
        raise RuntimeError(f"{name} is required to run the local API")
    return value


database_url = _required_setting("DATABASE_URL")
bearer_token = _required_setting("OPSPILOT_API_TOKEN")
scope_id = _required_setting("OPSPILOT_SCOPE_ID")
repository = SqlAlchemyIncidentRepository(database_url)
openai_client = None
knowledge_repository = None
report_generator = None
if os.environ.get("OPENAI_API_KEY", "").strip():
    openai_client = OpenAI(timeout=30.0, max_retries=0, base_url=API_BASE_URL)
    knowledge_repository = SqlAlchemyKnowledgeRepository(database_url)
    retriever = LocalRetriever(
        knowledge_repository, OpenAIEmbeddingProvider(cast(Any, openai_client))
    )
    report_generator = OpenAIReportGenerator(
        cast(Any, openai_client), retriever=retriever
    )
app = create_app(
    repository,
    bearer_token=bearer_token,
    scope_id=scope_id,
    database_ready=repository.is_ready,
    report_generator=report_generator,
)
app.router.add_event_handler("shutdown", repository.dispose)
if openai_client is not None:
    app.router.add_event_handler("shutdown", openai_client.close)
if knowledge_repository is not None:
    app.router.add_event_handler("shutdown", knowledge_repository.dispose)
