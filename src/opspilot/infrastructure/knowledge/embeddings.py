"""Pinned OpenAI embedding adapter; callers inject the SDK client."""

import math
from collections.abc import Sequence
from typing import Protocol, Self

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536


class EmbeddingData(Protocol):
    index: int
    embedding: Sequence[float]


class EmbeddingUsage(Protocol):
    total_tokens: int


class EmbeddingResponse(Protocol):
    data: Sequence[EmbeddingData]
    usage: EmbeddingUsage


class OpenAIEmbeddingsEndpoint(Protocol):
    def create(self, *, model: str, input: list[str]) -> EmbeddingResponse: ...


class OpenAIClient(Protocol):
    embeddings: OpenAIEmbeddingsEndpoint

    def with_options(self, *, max_retries: int) -> Self: ...


class OpenAIEmbeddingProvider:
    model = EMBEDDING_MODEL
    dimensions = EMBEDDING_DIMENSIONS

    def __init__(self, client: OpenAIClient) -> None:
        self._client = client.with_options(max_retries=0)
        self.last_usage_tokens = 0

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors, _ = self.embed_with_usage(texts)
        return vectors

    def embed_with_usage(self, texts: Sequence[str]) -> tuple[list[list[float]], int]:
        if not texts:
            self.last_usage_tokens = 0
            return [], 0
        response = self._client.embeddings.create(model=self.model, input=list(texts))
        if len(response.data) != len(texts):
            raise ValueError("embedding provider returned an unexpected item count")
        if sorted(item.index for item in response.data) != list(range(len(texts))):
            raise ValueError("embedding provider returned invalid indices")
        ordered = sorted(response.data, key=lambda item: item.index)
        vectors = [list(item.embedding) for item in ordered]
        if any(
            len(vector) != self.dimensions
            or not all(math.isfinite(value) for value in vector)
            for vector in vectors
        ):
            raise ValueError("embedding provider returned an invalid vector")
        usage_tokens = response.usage.total_tokens
        self.last_usage_tokens = usage_tokens
        return vectors, usage_tokens
