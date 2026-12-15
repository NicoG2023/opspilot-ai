from __future__ import annotations

from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date

import pytest

from opspilot.application.knowledge import (
    DocumentInput,
    EvidenceChunk,
    IndexedChunk,
)
from opspilot.infrastructure.knowledge import chunking
from opspilot.infrastructure.knowledge.chunking import chunk_document
from opspilot.infrastructure.knowledge.embeddings import OpenAIEmbeddingProvider
from opspilot.infrastructure.knowledge.ingestion import DocumentIngestor
from opspilot.infrastructure.knowledge.retrieval import LocalRetriever


class FakeRepository:
    def __init__(self) -> None:
        self.documents: set[tuple[str, str, str, str, str]] = set()
        self.cache: dict[tuple[str, str, str, str], list[float]] = {}
        self.saved: list[tuple[DocumentInput, str, list[IndexedChunk]]] = []
        self.metadata: dict[tuple[str, str, str, str, str], DocumentInput] = {}

    @contextmanager
    def lock_document_ingestion(
        self,
        *,
        scope_id: str,
        source_id: str,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
    ) -> Iterator[None]:
        yield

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

    def update_document_metadata(
        self,
        *,
        source: DocumentInput,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
    ) -> None:
        key = (
            source.scope_id,
            source.source_id,
            content_hash,
            embedding_model,
            chunking_version,
        )
        if key in self.documents:
            self.metadata[key] = source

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
            key := (
                source.scope_id,
                source.source_id,
                content_hash,
                embedding_model,
                chunking_version,
            )
        )
        self.metadata[key] = source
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


def test_chunker_uses_stable_line_range_section_locators() -> None:
    chunks = chunk_document(
        "# Database connection pool exhaustion\n\nPool saturation returns 503.\n"
        "# Deployment readiness checks\n\nReadiness fails before traffic shifts."
    )

    assert [chunk.locator for chunk in chunks] == [
        "lines:1-3",
        "lines:4-6",
    ]
    assert "Pool saturation" in chunks[0].text
    assert "Readiness fails" in chunks[1].text


def test_chunker_ignores_fenced_code_and_keeps_hash_in_heading() -> None:
    chunks = chunk_document(
        "## Restart procedure\n\n```sh\n# restart the service\n"
        "systemctl restart payments\n```\n\n## C#\n\nKeep C# in this title."
    )

    assert [chunk.locator for chunk in chunks] == ["lines:1-6", "lines:8-10"]
    assert "# restart the service" in chunks[0].text
    assert "C#" in chunks[1].text


def test_chunker_distinguishes_duplicate_headings_but_shares_long_section_ref() -> None:
    repeated = "## Steps\n\nfirst section\n\n## Steps\n\nsecond section"
    repeated_chunks = chunk_document(repeated)
    assert [chunk.locator for chunk in repeated_chunks] == [
        "lines:1-3",
        "lines:5-7",
    ]

    long_body = " ".join(f"word-{index}" for index in range(850))
    long_chunks = chunk_document(f"## Long section\n\n{long_body}")
    assert len(long_chunks) == 3
    assert {chunk.locator for chunk in long_chunks} == {"lines:1-3"}


def test_openai_embedder_pins_model_and_validates_dimensions() -> None:
    endpoint = FakeEmbeddingsEndpoint()
    client = FakeOpenAIClient(endpoint)
    provider = OpenAIEmbeddingProvider(client)

    vectors, usage_tokens = provider.embed_with_usage(["first", "second"])

    assert client.max_retries == 0
    assert endpoint.model == "text-embedding-3-small"
    assert endpoint.inputs == ["first", "second"]
    assert len(vectors) == 2
    assert len(vectors[0]) == 1536
    assert usage_tokens == 12
    assert provider.last_usage_tokens == 12


def test_openai_embedder_orders_vectors_by_response_index() -> None:
    class UnorderedEndpoint(FakeEmbeddingsEndpoint):
        def create(self, *, model: str, input: list[str]) -> object:
            return type(
                "Response",
                (),
                {
                    "data": [
                        type("Item", (), {"index": 1, "embedding": [0.2] * 1536}),
                        type("Item", (), {"index": 0, "embedding": [0.1] * 1536}),
                    ],
                    "usage": type("Usage", (), {"total_tokens": 2})(),
                },
            )()

    provider = OpenAIEmbeddingProvider(FakeOpenAIClient(UnorderedEndpoint()))

    vectors = provider.embed(["first", "second"])

    assert vectors == [[0.1] * 1536, [0.2] * 1536]


def test_openai_embedder_rejects_duplicate_response_indices() -> None:
    class DuplicateIndexEndpoint(FakeEmbeddingsEndpoint):
        def create(self, *, model: str, input: list[str]) -> object:
            return type(
                "Response",
                (),
                {
                    "data": [
                        type("Item", (), {"index": 0, "embedding": [0.1] * 1536}),
                        type("Item", (), {"index": 0, "embedding": [0.2] * 1536}),
                    ],
                    "usage": type("Usage", (), {"total_tokens": 2})(),
                },
            )()

    provider = OpenAIEmbeddingProvider(FakeOpenAIClient(DuplicateIndexEndpoint()))

    with pytest.raises(ValueError, match="indices"):
        provider.embed(["first", "second"])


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


def test_reingest_updates_source_metadata_without_reembedding() -> None:
    repository = FakeRepository()
    embedder = CountingEmbedder()
    ingestor = DocumentIngestor(repository, embedder)
    original = document()
    ingestor.ingest(original)
    updated = original.__class__(
        source_id=original.source_id,
        scope_id=original.scope_id,
        source_uri="https://docs.example/runbook",
        license="CC-BY-4.0",
        captured_at=date(2026, 12, 15),
        content=original.content,
    )

    result = ingestor.ingest(updated)

    key = (
        updated.scope_id,
        updated.source_id,
        result.version,
        embedder.model,
        chunking.CHUNKING_VERSION,
    )
    assert result.created is False
    assert repository.metadata[key] == updated
    assert len(embedder.calls) == 1
    assert len(repository.saved) == 1


def test_ingestion_rejects_wrong_declared_dimension_before_embedding() -> None:
    class BadEmbedder(CountingEmbedder):
        dimensions = 3

    repository = FakeRepository()
    embedder = BadEmbedder()
    with pytest.raises(ValueError, match="dimension"):
        DocumentIngestor(repository, embedder).ingest(document())

    assert embedder.calls == []
    assert repository.saved == []


def test_ingestion_rejects_unapproved_embedding_model_before_call() -> None:
    class OtherModel(CountingEmbedder):
        model = "text-embedding-3-large"

    embedder = OtherModel()
    with pytest.raises(ValueError, match="model"):
        DocumentIngestor(FakeRepository(), embedder).ingest(document())

    assert embedder.calls == []


def test_plain_text_chunks_share_the_full_document_locator() -> None:
    content = "\n".join(
        " ".join(f"word{line}-{word}" for word in range(50)) for line in range(1, 10)
    )

    chunks = chunk_document(content)

    assert len(chunks) == 2
    assert {chunk.locator for chunk in chunks} == {"lines:1-9"}


def test_concurrent_retrieval_keeps_embedding_usage_with_its_search() -> None:
    class UsageEmbedder:
        model = "text-embedding-3-small"
        dimensions = 1536

        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            raise AssertionError("retrieval should use per-call embedding usage")

        def embed_with_usage(
            self, texts: Sequence[str]
        ) -> tuple[list[list[float]], int]:
            return [[0.1] * self.dimensions], 11 if texts[0] == "first" else 22

    class SearchRepository:
        def search(self, **kwargs: object) -> list[EvidenceChunk]:
            return [EvidenceChunk("runbook", "a" * 64, "lines:1-2", "evidence")]

    retriever = LocalRetriever(SearchRepository(), UsageEmbedder())
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda query: retriever.search_with_usage(
                    query, scope_id="payments-team", top_k=5
                )[1],
                ("first", "second"),
            )
        )

    assert results == [11, 22]


def test_preamble_chunks_share_locator_separate_from_following_heading() -> None:
    preamble = "\n".join(
        " ".join(f"pre{line}-{word}" for word in range(160)) for line in range(1, 4)
    )
    body = "\n".join(
        " ".join(f"body{line}-{word}" for word in range(160)) for line in range(5, 8)
    )

    chunks = chunk_document(f"{preamble}\n## Details\n{body}")

    preamble_chunks = [chunk for chunk in chunks if "pre" in chunk.text]
    heading_chunks = [chunk for chunk in chunks if "body" in chunk.text]
    assert len(preamble_chunks) > 1
    assert {chunk.locator for chunk in preamble_chunks} == {"lines:1-3"}
    assert len(heading_chunks) > 1
    assert {chunk.locator for chunk in heading_chunks} == {"lines:4-7"}


def test_plain_text_locator_is_stable_across_chunk_size_changes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    content = "\n".join(
        " ".join(f"word{line}-{word}" for word in range(80)) for line in range(1, 5)
    )
    monkeypatch.setattr(chunking, "_MAX_WORDS", 100)
    monkeypatch.setattr(chunking, "_OVERLAP_WORDS", 10)
    first_chunks = chunk_document(content)

    monkeypatch.setattr(chunking, "_MAX_WORDS", 50)
    monkeypatch.setattr(chunking, "_OVERLAP_WORDS", 5)
    second_chunks = chunk_document(content)

    assert len(first_chunks) != len(second_chunks)
    assert {chunk.locator for chunk in first_chunks} == {"lines:1-4"}
    assert {chunk.locator for chunk in second_chunks} == {"lines:1-4"}
