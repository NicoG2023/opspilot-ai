"""Idempotent local ingestion with content-addressed embedding reuse."""

import hashlib
import math

from opspilot.application.knowledge import (
    DocumentInput,
    EmbeddingProvider,
    IndexedChunk,
    IngestionResult,
    KnowledgeRepository,
)
from opspilot.infrastructure.knowledge.chunking import CHUNKING_VERSION, chunk_document
from opspilot.infrastructure.knowledge.embeddings import (
    EMBEDDING_DIMENSIONS,
    EMBEDDING_MODEL,
)


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class DocumentIngestor:
    def __init__(
        self, repository: KnowledgeRepository, embedder: EmbeddingProvider
    ) -> None:
        self._repository = repository
        self._embedder = embedder

    def ingest(self, source: DocumentInput) -> IngestionResult:
        for name, value in (
            ("source_id", source.source_id),
            ("scope_id", source.scope_id),
            ("source_uri", source.source_uri),
            ("license", source.license),
        ):
            if not value.strip():
                raise ValueError(f"{name} must not be blank")
        if not source.content.strip():
            raise ValueError("document content must not be blank")
        if self._embedder.model != EMBEDDING_MODEL:
            raise ValueError("embedding provider model does not match the pinned model")
        if self._embedder.dimensions != EMBEDDING_DIMENSIONS:
            raise ValueError("embedding provider dimension does not match the schema")

        content_hash = _sha256(source.content)
        version = content_hash
        with self._repository.lock_document_ingestion(
            scope_id=source.scope_id,
            source_id=source.source_id,
            content_hash=content_hash,
            embedding_model=self._embedder.model,
            chunking_version=CHUNKING_VERSION,
        ):
            if self._repository.has_document(
                scope_id=source.scope_id,
                source_id=source.source_id,
                content_hash=content_hash,
                embedding_model=self._embedder.model,
                chunking_version=CHUNKING_VERSION,
            ):
                self._repository.update_document_metadata(
                    source=source,
                    content_hash=content_hash,
                    embedding_model=self._embedder.model,
                    chunking_version=CHUNKING_VERSION,
                )
                return IngestionResult(source.source_id, version, 0, 0, False)

            chunks = chunk_document(source.content)
            cached = self._repository.get_cached_embeddings(
                scope_id=source.scope_id,
                chunk_hashes=[chunk.digest for chunk in chunks],
                embedding_model=self._embedder.model,
                chunking_version=CHUNKING_VERSION,
            )
            missing_by_hash = {
                chunk.digest: chunk.text
                for chunk in chunks
                if chunk.digest not in cached
            }
            missing_hashes = list(missing_by_hash)
            new_embeddings = (
                self._embedder.embed(
                    [missing_by_hash[digest] for digest in missing_hashes]
                )
                if missing_hashes
                else []
            )
            if len(new_embeddings) != len(missing_hashes):
                raise ValueError("embedding provider returned an unexpected item count")
            for digest, vector in zip(missing_hashes, new_embeddings, strict=True):
                if len(vector) != self._embedder.dimensions or not all(
                    math.isfinite(value) for value in vector
                ):
                    raise ValueError("embedding provider returned an invalid vector")
                cached[digest] = vector

            indexed = [
                IndexedChunk(
                    chunk.digest, chunk.locator, chunk.text, cached[chunk.digest]
                )
                for chunk in chunks
            ]
            self._repository.save_document(
                source=source,
                version=version,
                content_hash=content_hash,
                embedding_model=self._embedder.model,
                chunking_version=CHUNKING_VERSION,
                chunks=indexed,
            )
            return IngestionResult(
                source.source_id,
                version,
                len(indexed),
                len(missing_hashes),
                True,
            )
