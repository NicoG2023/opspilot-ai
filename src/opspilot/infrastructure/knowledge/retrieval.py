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
        evidence, _ = self.search_with_usage(query, scope_id=scope_id, top_k=top_k)
        return evidence

    def search_with_usage(
        self, query: str, *, scope_id: str, top_k: int = 5
    ) -> tuple[list[EvidenceChunk], int]:
        if not query.strip():
            raise ValueError("query must not be blank")
        if not scope_id.strip():
            raise ValueError("scope_id must not be blank")
        if not 1 <= top_k <= 50:
            raise ValueError("top_k must be between 1 and 50")
        embed_with_usage = getattr(self._embedder, "embed_with_usage", None)
        if callable(embed_with_usage):
            vectors, embedding_tokens = embed_with_usage([query])
        else:
            vectors = self._embedder.embed([query])
            embedding_tokens = 0
        if len(vectors) != 1 or len(vectors[0]) != self._embedder.dimensions:
            raise ValueError("embedding provider returned an invalid query vector")
        return (
            self._repository.search(
                scope_id=scope_id,
                query=query,
                query_embedding=vectors[0],
                embedding_model=self._embedder.model,
                chunking_version=CHUNKING_VERSION,
                top_k=top_k,
            ),
            embedding_tokens,
        )
