"""Shared document and evidence contracts for local knowledge retrieval."""

from collections.abc import Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import date
from typing import Protocol


@dataclass(frozen=True, slots=True)
class DocumentInput:
    source_id: str
    scope_id: str
    source_uri: str
    license: str
    captured_at: date
    content: str


@dataclass(frozen=True, slots=True)
class TextChunk:
    digest: str
    locator: str
    text: str


@dataclass(frozen=True, slots=True)
class IndexedChunk:
    digest: str
    locator: str
    text: str
    embedding: Sequence[float]


@dataclass(frozen=True, slots=True)
class EvidenceChunk:
    source_id: str
    version: str
    locator: str
    text: str


@dataclass(frozen=True, slots=True)
class IngestionResult:
    source_id: str
    version: str
    chunk_count: int
    embedded_count: int
    created: bool


class EmbeddingProvider(Protocol):
    model: str
    dimensions: int

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class KnowledgeRepository(Protocol):
    def lock_document_ingestion(
        self,
        *,
        scope_id: str,
        source_id: str,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
    ) -> AbstractContextManager[None]: ...

    def has_document(
        self,
        *,
        scope_id: str,
        source_id: str,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
    ) -> bool: ...

    def update_document_metadata(
        self,
        *,
        source: DocumentInput,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
    ) -> None: ...

    def get_cached_embeddings(
        self,
        *,
        scope_id: str,
        chunk_hashes: Sequence[str],
        embedding_model: str,
        chunking_version: str,
    ) -> dict[str, list[float]]: ...

    def save_document(
        self,
        *,
        source: DocumentInput,
        version: str,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
        chunks: Sequence[IndexedChunk],
    ) -> None: ...

    def search(
        self,
        *,
        scope_id: str,
        query: str,
        query_embedding: Sequence[float],
        embedding_model: str,
        chunking_version: str,
        top_k: int,
    ) -> list[EvidenceChunk]: ...
