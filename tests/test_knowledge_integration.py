from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from opspilot.application.knowledge import DocumentInput
from opspilot.infrastructure.knowledge.embeddings import EMBEDDING_DIMENSIONS
from opspilot.infrastructure.knowledge.ingestion import DocumentIngestor
from opspilot.infrastructure.knowledge.retrieval import LocalRetriever
from opspilot.infrastructure.persistence.knowledge import SqlAlchemyKnowledgeRepository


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
    assert payment_results[0].locator == "Database connection pool exhaustion"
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
