import hashlib
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date
from pathlib import Path
from threading import Barrier, Event, Lock
from time import monotonic, sleep

import pytest
from sqlalchemy import create_engine
from sqlalchemy import text as sql_text
from sqlalchemy.engine import Connection
from sqlalchemy.pool import NullPool

from opspilot.application.knowledge import DocumentInput, IndexedChunk, IngestionResult
from opspilot.infrastructure.knowledge.chunking import CHUNKING_VERSION
from opspilot.infrastructure.knowledge.embeddings import (
    EMBEDDING_DIMENSIONS,
    EMBEDDING_MODEL,
)
from opspilot.infrastructure.knowledge.ingestion import DocumentIngestor
from opspilot.infrastructure.knowledge.retrieval import LocalRetriever
from opspilot.infrastructure.persistence.knowledge import (
    SqlAlchemyKnowledgeRepository,
    document_ingestion_lock_key,
)


class DeterministicEmbedder:
    model = "text-embedding-3-small"
    dimensions = EMBEDDING_DIMENSIONS

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        vectors = []
        for text in texts:
            normalized = text.casefold()
            vector = [0.0] * self.dimensions
            vector[0 if "pool" in normalized or "database" in normalized else 1] = 1.0
            vectors.append(vector)
        return vectors


def source(content: str, *, scope_id: str, source_id: str) -> DocumentInput:
    return DocumentInput(
        source_id=source_id,
        scope_id=scope_id,
        source_uri="datasets/corpus/payments-synthetic.md",
        license="Apache-2.0 synthetic",
        captured_at=date(2026, 12, 14),
        content=content,
    )


@pytest.mark.integration
def test_postgres_ingestion_retrieval_and_scope_filtering(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
) -> None:
    corpus = Path("datasets/corpus/payments-synthetic.md").read_text()
    embedder = DeterministicEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    ingestor.ingest(
        source(
            corpus,
            scope_id="payments-team",
            source_id="synthetic-runbook-payments-v1",
        )
    )
    ingestor.ingest(
        source(
            "## Dependency outage\n\nPrivate service beta secret outage.",
            scope_id="other-team",
            source_id="other-team-private-runbook",
        )
    )
    retriever = LocalRetriever(knowledge_repository, embedder)

    payment_results = retriever.search(
        "database connection pool saturation", scope_id="payments-team"
    )
    other_results = retriever.search(
        "private beta secret outage", scope_id="other-team"
    )

    assert payment_results[0].source_id == "synthetic-runbook-payments-v1"
    assert payment_results[0].locator == "lines:7-14"
    assert all(
        item.source_id != "other-team-private-runbook" for item in payment_results
    )
    assert all(item.source_id == "other-team-private-runbook" for item in other_results)


@pytest.mark.integration
def test_postgres_reuses_cached_embeddings_for_shared_chunk(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
) -> None:
    embedder = DeterministicEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    content = "## Deployment readiness checks\n\nWait for readiness probes."

    ingestor.ingest(source(content, scope_id="payments-team", source_id="runbook-a"))
    ingestor.ingest(source(content, scope_id="payments-team", source_id="runbook-b"))

    assert len(embedder.calls) == 1
    assert len(embedder.calls[0]) == 1


@pytest.mark.integration
def test_retrieval_uses_only_latest_source_version(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
) -> None:
    embedder = DeterministicEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    old_source = source(
        "## Database connection pool exhaustion\n\nOld connection pool limit was 8.",
        scope_id="payments-team",
        source_id="synthetic-runbook-payments-v1",
    )
    new_source = replace(
        old_source,
        content="## Database connection pool exhaustion\n\nCurrent pool limit is 20.",
    )
    ingestor.ingest(old_source)
    ingestor.ingest(new_source)

    results = LocalRetriever(knowledge_repository, embedder).search(
        "current connection pool limit", scope_id="payments-team"
    )

    assert len(results) == 1
    assert "Current pool limit is 20" in results[0].text


@pytest.mark.integration
def test_retrieval_excludes_legacy_chunking_evidence_until_reingested(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
) -> None:
    embedder = DeterministicEmbedder()
    content = "\n".join(
        " ".join([f"pool capacity marker line{line}" for _ in range(50)])
        for line in range(1, 10)
    )
    document = source(content, scope_id="payments-team", source_id="legacy-runbook")
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    legacy_vector = [0.0] * EMBEDDING_DIMENSIONS
    legacy_vector[0] = 1.0
    knowledge_repository.save_document(
        source=document,
        version=content_hash,
        content_hash=content_hash,
        embedding_model=EMBEDDING_MODEL,
        chunking_version="sections-400-40-line-locators-v2",
        chunks=[
            IndexedChunk(
                "legacy-first", "lines:1-8", "pool stale evidence", legacy_vector
            ),
            IndexedChunk(
                "legacy-second", "lines:8-9", "pool stale evidence", legacy_vector
            ),
        ],
    )
    retriever = LocalRetriever(knowledge_repository, embedder)

    assert retriever.search("pool capacity", scope_id="payments-team") == []

    ingestor = DocumentIngestor(knowledge_repository, embedder)
    result = ingestor.ingest(document)
    results = retriever.search("pool capacity", scope_id="payments-team")

    assert result.created is True
    assert result.version == content_hash
    assert results
    assert {item.version for item in results} == {content_hash}
    assert {item.locator for item in results} == {"lines:1-9"}
    assert CHUNKING_VERSION == "sections-400-40-complete-section-v3"


@pytest.mark.integration
def test_postgres_idempotent_reingestion_keeps_one_document_and_chunk_set(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
    integration_database_url: str,
) -> None:
    embedder = DeterministicEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    document = source(
        "## Database connection pool exhaustion\n\nPool remains saturated.",
        scope_id="payments-team",
        source_id="idempotent-runbook",
    )

    first = ingestor.ingest(document)
    second = ingestor.ingest(document)

    engine = create_engine(integration_database_url)
    try:
        with engine.connect() as connection:
            document_count = connection.scalar(
                sql_text("SELECT count(*) FROM documents")
            )
            chunk_count = connection.scalar(
                sql_text("SELECT count(*) FROM document_chunks")
            )
    finally:
        engine.dispose()
    assert first.created is True
    assert second.created is False
    assert first.version == second.version
    assert len(embedder.calls) == 1
    assert document_count == 1
    assert chunk_count == 1


@pytest.mark.integration
def test_postgres_serializes_concurrent_ingestion_before_embedding(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
    integration_database_url: str,
) -> None:
    class BlockingEmbedder(DeterministicEmbedder):
        def __init__(self) -> None:
            super().__init__()
            self.first_call = Event()
            self.release_first_call = Event()
            self.calls_lock = Lock()

        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            with self.calls_lock:
                self.calls.append(list(texts))
                first_call = len(self.calls) == 1
            if first_call:
                self.first_call.set()
                if not self.release_first_call.wait(timeout=10):
                    raise TimeoutError("test did not release the first embedding call")
            vectors = []
            for value in texts:
                vector = [0.0] * self.dimensions
                vector[0 if "pool" in value.casefold() else 1] = 1.0
                vectors.append(vector)
            return vectors

    knowledge_repository.dispose()
    knowledge_repository._engine = create_engine(
        integration_database_url, pool_size=2, max_overflow=0, pool_timeout=1
    )
    embedder = BlockingEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    document = source(
        "## Database connection pool exhaustion\n\nPool remains saturated.",
        scope_id="payments-team",
        source_id="concurrent-runbook",
    )
    engine = create_engine(integration_database_url)

    def advisory_lock_waiting() -> bool:
        with engine.connect() as connection:
            return bool(
                connection.scalar(
                    sql_text(
                        "SELECT EXISTS (SELECT 1 FROM pg_stat_activity "
                        "WHERE wait_event_type = 'Lock' "
                        "AND query LIKE '%pg_advisory_lock%' "
                        "AND pid <> pg_backend_pid())"
                    )
                )
            )

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(ingestor.ingest, document)
            assert embedder.first_call.wait(timeout=5)

            second_started = Event()

            def run_second() -> IngestionResult:
                second_started.set()
                return ingestor.ingest(document)

            second = executor.submit(run_second)
            try:
                assert second_started.wait(timeout=5)

                deadline = monotonic() + 5
                waiting = False
                duplicate_call = False
                while monotonic() < deadline:
                    with embedder.calls_lock:
                        duplicate_call = len(embedder.calls) > 1
                    waiting = advisory_lock_waiting()
                    if duplicate_call or waiting:
                        break
                    sleep(0.01)

                assert not duplicate_call
                assert waiting
                with embedder.calls_lock:
                    assert len(embedder.calls) == 1
                embedder.release_first_call.set()
                first_result = first.result(timeout=5)
                second_result = second.result(timeout=5)
            finally:
                embedder.release_first_call.set()
    finally:
        engine.dispose()

    assert first_result.created is True
    assert second_result.created is False
    assert first_result.version == second_result.version
    with embedder.calls_lock:
        assert len(embedder.calls) == 1


@pytest.mark.integration
def test_postgres_releases_ingestion_lock_after_embedding_failure(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
    integration_database_url: str,
) -> None:
    class FailOnceEmbedder(DeterministicEmbedder):
        def __init__(self) -> None:
            super().__init__()
            self.attempts = 0

        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            self.attempts += 1
            if self.attempts == 1:
                self.calls.append(list(texts))
                raise RuntimeError("synthetic provider failure")
            return super().embed(texts)

    embedder = FailOnceEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    document = source(
        "## Database connection pool exhaustion\n\nPool remains saturated.",
        scope_id="payments-team",
        source_id="retry-after-failure",
    )

    with pytest.raises(RuntimeError, match="synthetic provider failure"):
        ingestor.ingest(document)

    lock_key = document_ingestion_lock_key(
        scope_id=document.scope_id,
        source_id=document.source_id,
        content_hash=hashlib.sha256(document.content.encode()).hexdigest(),
        embedding_model=EMBEDDING_MODEL,
        chunking_version=CHUNKING_VERSION,
    )
    engine = create_engine(integration_database_url, poolclass=NullPool)
    try:
        with engine.connect() as connection:
            acquired = connection.scalar(
                sql_text("SELECT pg_try_advisory_lock(hashtextextended(:key, 0))"),
                {"key": lock_key},
            )
            assert acquired is True
            connection.execute(
                sql_text("SELECT pg_advisory_unlock(hashtextextended(:key, 0))"),
                {"key": lock_key},
            )
            connection.commit()
    finally:
        engine.dispose()
    result = ingestor.ingest(document)

    engine = create_engine(integration_database_url)
    try:
        with engine.connect() as connection:
            document_count = connection.scalar(
                sql_text("SELECT count(*) FROM documents WHERE source_id = :source_id"),
                {"source_id": document.source_id},
            )
    finally:
        engine.dispose()
    assert result.created is True
    assert embedder.attempts == 2
    assert document_count == 1


@pytest.mark.integration
def test_postgres_preserves_ingestion_error_when_unlock_fails(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_execute = Connection.execute
    original_invalidate = Connection.invalidate
    invalidated = False

    def fail_unlock(
        self: Connection, statement: object, *args: object, **kwargs: object
    ):
        if "pg_advisory_unlock" in str(statement):
            raise RuntimeError("synthetic unlock failure")
        return original_execute(self, statement, *args, **kwargs)

    def record_invalidation(self: Connection, *args: object, **kwargs: object) -> None:
        nonlocal invalidated
        invalidated = True
        original_invalidate(self, *args, **kwargs)

    monkeypatch.setattr(Connection, "execute", fail_unlock)
    monkeypatch.setattr(Connection, "invalidate", record_invalidation)
    with (
        pytest.raises(ValueError, match="synthetic ingestion failure"),
        knowledge_repository.lock_document_ingestion(
            scope_id="payments-team",
            source_id="cleanup-error",
            content_hash="content-hash",
            embedding_model=EMBEDDING_MODEL,
            chunking_version=CHUNKING_VERSION,
        ),
    ):
        raise ValueError("synthetic ingestion failure")
    assert invalidated


@pytest.mark.integration
def test_postgres_surfaces_unlock_error_after_successful_ingestion(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_execute = Connection.execute
    original_invalidate = Connection.invalidate
    invalidated = False

    def fail_unlock(
        self: Connection, statement: object, *args: object, **kwargs: object
    ):
        if "pg_advisory_unlock" in str(statement):
            raise RuntimeError("synthetic unlock failure")
        return original_execute(self, statement, *args, **kwargs)

    def record_invalidation(self: Connection, *args: object, **kwargs: object) -> None:
        nonlocal invalidated
        invalidated = True
        original_invalidate(self, *args, **kwargs)

    monkeypatch.setattr(Connection, "execute", fail_unlock)
    monkeypatch.setattr(Connection, "invalidate", record_invalidation)
    with (
        pytest.raises(RuntimeError, match="synthetic unlock failure"),
        knowledge_repository.lock_document_ingestion(
            scope_id="payments-team",
            source_id="cleanup-success",
            content_hash="content-hash",
            embedding_model=EMBEDDING_MODEL,
            chunking_version=CHUNKING_VERSION,
        ),
    ):
        pass
    assert invalidated


@pytest.mark.integration
def test_postgres_concurrent_same_source_in_different_scopes_stays_isolated(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
    integration_database_url: str,
) -> None:
    class ConcurrentEmbedder(DeterministicEmbedder):
        def __init__(self) -> None:
            super().__init__()
            self.concurrent_calls = Barrier(2)

        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            self.calls.append(list(texts))
            self.concurrent_calls.wait(timeout=5)
            vectors = []
            for value in texts:
                vector = [0.0] * self.dimensions
                vector[0 if "pool" in value.casefold() else 1] = 1.0
                vectors.append(vector)
            return vectors

    embedder = ConcurrentEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    content = "## Database connection pool exhaustion\n\nPool remains saturated."
    documents = [
        source(content, scope_id="team-a", source_id="shared-source-id"),
        source(content, scope_id="team-b", source_id="shared-source-id"),
    ]

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(ingestor.ingest, documents))

    engine = create_engine(integration_database_url)
    try:
        with engine.connect() as connection:
            scopes = set(
                connection.scalars(
                    sql_text(
                        "SELECT DISTINCT scope_id FROM documents "
                        "WHERE source_id = :source_id"
                    ),
                    {"source_id": "shared-source-id"},
                ).all()
            )
    finally:
        engine.dispose()
    assert all(result.created for result in results)
    assert len(embedder.calls) == 2
    assert scopes == {"team-a", "team-b"}


@pytest.mark.integration
def test_postgres_model_dimension_mismatch_fails_before_call_or_insert(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
    integration_database_url: str,
) -> None:
    class WrongDimensionEmbedder(DeterministicEmbedder):
        dimensions = EMBEDDING_DIMENSIONS - 1

    embedder = WrongDimensionEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)

    with pytest.raises(ValueError, match="dimension"):
        ingestor.ingest(
            source(
                "## Database connection pool exhaustion\n\nPool remains saturated.",
                scope_id="payments-team",
                source_id="bad-dimension",
            )
        )

    engine = create_engine(integration_database_url)
    try:
        with engine.connect() as connection:
            document_count = connection.scalar(
                sql_text("SELECT count(*) FROM documents")
            )
    finally:
        engine.dispose()
    assert embedder.calls == []
    assert document_count == 0


@pytest.mark.integration
def test_postgres_reingest_updates_provenance_without_new_embeddings(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
    integration_database_url: str,
) -> None:
    embedder = DeterministicEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    original = source(
        "## Database connection pool exhaustion\n\nPool remains saturated.",
        scope_id="payments-team",
        source_id="metadata-runbook",
    )
    ingestor.ingest(original)
    corrected = replace(
        original,
        source_uri="https://docs.example/payments/runbook",
        license="CC-BY-4.0",
        captured_at=date(2026, 12, 15),
    )

    result = ingestor.ingest(corrected)

    engine = create_engine(integration_database_url)
    try:
        with engine.connect() as connection:
            metadata = connection.execute(
                sql_text(
                    "SELECT source_uri, license, captured_at FROM documents "
                    "WHERE scope_id = :scope_id AND source_id = :source_id"
                ),
                {"scope_id": corrected.scope_id, "source_id": corrected.source_id},
            ).one()
            document_count = connection.scalar(
                sql_text("SELECT count(*) FROM documents")
            )
    finally:
        engine.dispose()
    assert result.created is False
    assert tuple(metadata) == (
        corrected.source_uri,
        corrected.license,
        corrected.captured_at,
    )
    assert document_count == 1
    assert len(embedder.calls) == 1


@pytest.mark.integration
def test_same_source_id_does_not_cross_scope(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
) -> None:
    embedder = DeterministicEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    ingestor.ingest(
        source(
            "## Database connection pool exhaustion\n\nInternal pool marker blue.",
            scope_id="team-a",
            source_id="shared-source-id",
        )
    )
    ingestor.ingest(
        source(
            "## Database connection pool exhaustion\n\nInternal pool marker red.",
            scope_id="team-b",
            source_id="shared-source-id",
        )
    )

    results = LocalRetriever(knowledge_repository, embedder).search(
        "internal pool marker", scope_id="team-a"
    )

    assert len(results) == 1
    assert results[0].source_id == "shared-source-id"
    assert "blue" in results[0].text
    assert all("red" not in item.text for item in results)


@pytest.mark.integration
def test_lexical_search_finds_item_outside_semantic_candidate_window(
    knowledge_repository: SqlAlchemyKnowledgeRepository,
) -> None:
    class LexicalOnlyEmbedder(DeterministicEmbedder):
        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            vectors: list[list[float]] = []
            for value in texts:
                vector = [0.0] * self.dimensions
                if value == "rare zebra marker":
                    vector[0] = 1.0
                elif "rare zebra marker outage" in value:
                    vector[1] = 1.0
                else:
                    vector[0] = 1.0
                vectors.append(vector)
            self.calls.append(list(texts))
            return vectors

    embedder = LexicalOnlyEmbedder()
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    for index in range(22):
        ingestor.ingest(
            source(
                f"## Generic section {index}\n\nOrdinary pool capacity notes.",
                scope_id="payments-team",
                source_id=f"generic-{index:02d}",
            )
        )
    ingestor.ingest(
        source(
            "## Rare marker\n\nrare zebra marker outage evidence.",
            scope_id="payments-team",
            source_id="lexical-only-target",
        )
    )

    results = LocalRetriever(knowledge_repository, embedder).search(
        "rare zebra marker", scope_id="payments-team", top_k=2
    )

    assert any(result.source_id == "lexical-only-target" for result in results)
    assert any(result.locator == "lines:1-3" for result in results)
