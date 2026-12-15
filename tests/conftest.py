import os
from collections.abc import Callable, Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from opspilot.infrastructure.persistence.incidents import SqlAlchemyIncidentRepository


@pytest.fixture(scope="session")
def integration_database_url() -> str:
    database_url = os.environ.get("OPSPILOT_TEST_DATABASE_URL")
    if not database_url:
        pytest.fail(
            "OPSPILOT_TEST_DATABASE_URL is required; start the disposable "
            "Compose test-db service and set its URL"
        )

    engine = create_engine(database_url)
    with engine.connect() as connection:
        tables = (
            connection.execute(
                text(
                    "SELECT tablename FROM pg_tables "
                    "WHERE schemaname = 'public' ORDER BY tablename"
                )
            )
            .scalars()
            .all()
        )
    engine.dispose()
    if tables:
        pytest.fail(
            "OPSPILOT_TEST_DATABASE_URL must point to a fresh empty database; "
            f"found tables: {', '.join(tables)}"
        )

    config = Config("alembic.ini")
    config.attributes["database_url"] = database_url
    old_database_url = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = "postgresql+psycopg://unused:unused@127.0.0.1:1/decoy"
    try:
        command.upgrade(config, "head")
    finally:
        if old_database_url is None:
            os.environ.pop("DATABASE_URL")
        else:
            os.environ["DATABASE_URL"] = old_database_url
    return database_url


@pytest.fixture
def clean_incidents(integration_database_url: str) -> Iterator[Callable[[], None]]:
    engine = create_engine(integration_database_url)

    def clean() -> None:
        with engine.begin() as connection:
            connection.execute(text("TRUNCATE TABLE incidents"))

    try:
        yield clean
    finally:
        engine.dispose()


@pytest.fixture
def incident_repository(
    integration_database_url: str,
    clean_incidents: Callable[[], None],
) -> Iterator[SqlAlchemyIncidentRepository]:
    clean_incidents()
    repository = SqlAlchemyIncidentRepository(integration_database_url)
    try:
        yield repository
    finally:
        try:
            clean_incidents()
        finally:
            repository.dispose()


@pytest.fixture
def knowledge_repository(integration_database_url: str) -> Iterator[object]:
    from opspilot.infrastructure.persistence.knowledge import (
        SqlAlchemyKnowledgeRepository,
    )

    engine = create_engine(integration_database_url)
    repository = SqlAlchemyKnowledgeRepository(integration_database_url)

    def clean() -> None:
        with engine.begin() as connection:
            connection.execute(
                text("TRUNCATE TABLE document_chunks, documents CASCADE")
            )

    clean()
    try:
        yield repository
    finally:
        try:
            clean()
        finally:
            repository.dispose()
            engine.dispose()
