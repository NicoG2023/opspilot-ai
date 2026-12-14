from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

import pytest

from opspilot.application.knowledge import (
    DocumentInput,
    IndexedChunk,
)
from opspilot.infrastructure.knowledge.chunking import chunk_document
from opspilot.infrastructure.knowledge.embeddings import OpenAIEmbeddingProvider
from opspilot.infrastructure.knowledge.ingestion import DocumentIngestor


class FakeRepository:
    def __init__(self) -> None:
        self.documents: set[tuple[str, str, str, str, str]] = set()
        self.cache: dict[tuple[str, str, str, str], list[float]] = {}
        self.saved: list[tuple[DocumentInput, str, list[IndexedChunk]]] = []

    def has_document(
        self,
        *,
        scope_id: str,
        source_id: str,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
    ) -> bool:
        return (
            scope_id,
            source_id,
            content_hash,
            embedding_model,
            chunking_version,
        ) in self.documents

    def get_cached_embeddings(
        self,
        *,
        scope_id: str,
        chunk_hashes: Sequence[str],
        embedding_model: str,
        chunking_version: str,
    ) -> dict[str, list[float]]:
        return {
            chunk_hash: self.cache[
                (scope_id, chunk_hash, embedding_model, chunking_version)
            ]
            for chunk_hash in chunk_hashes
            if (scope_id, chunk_hash, embedding_model, chunking_version) in self.cache
        }

    def save_document(
        self,
        *,
        source: DocumentInput,
        version: str,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
        chunks: Sequence[IndexedChunk],
    ) -> None:
        self.documents.add(
            (
                source.scope_id,
                source.source_id,
                content_hash,
                embedding_model,
                chunking_version,
            )
        )
        saved = list(chunks)
        self.saved.append((source, version, saved))
        for chunk in saved:
            self.cache[
                (source.scope_id, chunk.digest, embedding_model, chunking_version)
            ] = list(chunk.embedding)


@dataclass
class FakeEmbeddingsEndpoint:
    model: str | None = None
    inputs: list[str] | None = None

    def create(self, *, model: str, input: list[str]) -> object:
        self.model = model
        self.inputs = input
        return type(
            "Response",
            (),
            {
                "data": [
                    type("Item", (), {"index": i, "embedding": [0.1] * 1536})
                    for i, _ in enumerate(input)
                ],
                "usage": type("Usage", (), {"total_tokens": 12})(),
            },
        )()


@dataclass
class FakeOpenAIClient:
    embeddings: FakeEmbeddingsEndpoint
    max_retries: int | None = None

    def with_options(self, *, max_retries: int) -> FakeOpenAIClient:
        self.max_retries = max_retries
        return self


class CountingEmbedder:
    model = "text-embedding-3-small"
    dimensions = 1536

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        return [[0.1] * self.dimensions for _ in texts]


def document(
    *, source_id: str = "runbook-v1", content: str | None = None
) -> DocumentInput:
    return DocumentInput(
        source_id=source_id,
        scope_id="payments-team",
        source_uri="datasets/corpus/payments.md",
        license="CC0-1.0 synthetic",
        captured_at=date(2026, 12, 14),
        content=content
        or "# Database connection pool exhaustion\n\nPool saturation returns 503.",
    )


def test_chunker_uses_exact_heading_as_stable_locator() -> None:
    chunks = chunk_document(
        "# Database connection pool exhaustion\n\nPool saturation returns 503.\n"
        "# Deployment readiness checks\n\nReadiness fails before traffic shifts."
    )

    assert [chunk.locator for chunk in chunks] == [
        "Database connection pool exhaustion",
        "Deployment readiness checks",
    ]
    assert "Pool saturation" in chunks[0].text
    assert "Readiness fails" in chunks[1].text


def test_openai_embedder_pins_model_and_validates_dimensions() -> None:
    endpoint = FakeEmbeddingsEndpoint()
    client = FakeOpenAIClient(endpoint)
    provider = OpenAIEmbeddingProvider(client)

    vectors = provider.embed(["first", "second"])

    assert client.max_retries == 0
    assert endpoint.model == "text-embedding-3-small"
    assert endpoint.inputs == ["first", "second"]
    assert len(vectors) == 2
    assert len(vectors[0]) == 1536
    assert provider.last_usage_tokens == 12


def test_ingestion_reuses_embeddings_for_same_content_and_skips_same_version() -> None:
    repository = FakeRepository()
    embedder = CountingEmbedder()
    ingestor = DocumentIngestor(repository, embedder)
    source = document()

    first = ingestor.ingest(source)
    repeated = ingestor.ingest(source)
    same_content_new_source = ingestor.ingest(document(source_id="same-body"))

    assert first.created is True
    assert repeated.created is False
    assert same_content_new_source.created is True
    assert len(embedder.calls) == 1
    assert len(repository.saved) == 2
    assert first.version == repeated.version


def test_ingestion_rejects_wrong_dimension_before_persisting() -> None:
    class BadEmbedder(CountingEmbedder):
        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            self.calls.append(list(texts))
            return [[0.1]]

    repository = FakeRepository()
    with pytest.raises(ValueError, match="invalid vector"):
        DocumentIngestor(repository, BadEmbedder()).ingest(document())

    assert repository.saved == []


def test_plain_text_chunks_have_distinct_stable_line_ranges() -> None:
    content = "\n".join(
        " ".join(f"word{line}-{word}" for word in range(50)) for line in range(1, 10)
    )

    chunks = chunk_document(content)

    assert [chunk.locator for chunk in chunks] == ["lines:1-8", "lines:8-9"]
