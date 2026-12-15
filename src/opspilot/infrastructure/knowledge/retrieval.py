"""Scoped hybrid retrieval over the local knowledge repository."""

from opspilot.application.knowledge import (
    EmbeddingProvider,
    EvidenceChunk,
    KnowledgeRepository,
)
from opspilot.infrastructure.knowledge.chunking import CHUNKING_VERSION


class LocalRetriever:
    def __init__(
        self, repository: KnowledgeRepository, embedder: EmbeddingProvider
    ) -> None:
        self._repository = repository
        self._embedder = embedder

    def search(
        self, query: str, *, scope_id: str, top_k: int = 5
    ) -> list[EvidenceChunk]:
        if not query.strip():
            raise ValueError("query must not be blank")
        if not scope_id.strip():
            raise ValueError("scope_id must not be blank")
        if not 1 <= top_k <= 50:
            raise ValueError("top_k must be between 1 and 50")
        vectors = self._embedder.embed([query])
        if len(vectors) != 1 or len(vectors[0]) != self._embedder.dimensions:
            raise ValueError("embedding provider returned an invalid query vector")
        return self._repository.search(
            scope_id=scope_id,
            query=query,
            query_embedding=vectors[0],
            embedding_model=self._embedder.model,
            chunking_version=CHUNKING_VERSION,
            top_k=top_k,
        )
