"""PostgreSQL repository for scoped documents, chunks, and retrieval."""

import json
import sys
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from uuid import uuid4

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import bindparam, create_engine, select, text, update
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from opspilot.application.knowledge import (
    DocumentInput,
    EvidenceChunk,
    IndexedChunk,
    KnowledgeRepository,
)
from opspilot.infrastructure.knowledge.embeddings import EMBEDDING_DIMENSIONS
from opspilot.infrastructure.persistence.models import DocumentChunk, KnowledgeDocument


def document_ingestion_lock_key(
    *,
    scope_id: str,
    source_id: str,
    content_hash: str,
    embedding_model: str,
    chunking_version: str,
) -> str:
    return json.dumps(
        [scope_id, source_id, content_hash, embedding_model, chunking_version],
        separators=(",", ":"),
    )


class SqlAlchemyKnowledgeRepository(KnowledgeRepository):
    def __init__(self, database_url: str) -> None:
        self._engine = create_engine(database_url)
        self._lock_engine = create_engine(database_url, poolclass=NullPool)

    def dispose(self) -> None:
        self._engine.dispose()
        self._lock_engine.dispose()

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
        lock_key = document_ingestion_lock_key(
            scope_id=scope_id,
            source_id=source_id,
            content_hash=content_hash,
            embedding_model=embedding_model,
            chunking_version=chunking_version,
        )
        with self._lock_engine.connect() as connection:
            acquired = False
            try:
                connection.execute(
                    text("SELECT pg_advisory_lock(hashtextextended(:lock_key, 0))"),
                    {"lock_key": lock_key},
                )
                acquired = True
                connection.commit()
                yield
            finally:
                active_error = sys.exception()
                if acquired:
                    try:
                        connection.execute(
                            text(
                                "SELECT pg_advisory_unlock("
                                "hashtextextended(:lock_key, 0))"
                            ),
                            {"lock_key": lock_key},
                        )
                        connection.commit()
                    except Exception:
                        connection.invalidate()
                        if active_error is None:
                            raise

    def has_document(
        self,
        *,
        scope_id: str,
        source_id: str,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
    ) -> bool:
        statement = select(KnowledgeDocument.id).where(
            KnowledgeDocument.scope_id == scope_id,
            KnowledgeDocument.source_id == source_id,
            KnowledgeDocument.content_hash == content_hash,
            KnowledgeDocument.embedding_model == embedding_model,
            KnowledgeDocument.chunking_version == chunking_version,
        )
        with Session(self._engine) as session:
            return session.scalar(statement) is not None

    def update_document_metadata(
        self,
        *,
        source: DocumentInput,
        content_hash: str,
        embedding_model: str,
        chunking_version: str,
    ) -> None:
        statement = (
            update(KnowledgeDocument)
            .where(
                KnowledgeDocument.scope_id == source.scope_id,
                KnowledgeDocument.source_id == source.source_id,
                KnowledgeDocument.content_hash == content_hash,
                KnowledgeDocument.embedding_model == embedding_model,
                KnowledgeDocument.chunking_version == chunking_version,
            )
            .values(
                source_uri=source.source_uri,
                license=source.license,
                captured_at=source.captured_at,
            )
        )
        with Session(self._engine) as session, session.begin():
            session.execute(statement)

    def get_cached_embeddings(
        self,
        *,
        scope_id: str,
        chunk_hashes: Sequence[str],
        embedding_model: str,
        chunking_version: str,
    ) -> dict[str, list[float]]:
        if not chunk_hashes:
            return {}
        statement = (
            select(DocumentChunk.chunk_hash, DocumentChunk.embedding)
            .join(KnowledgeDocument, KnowledgeDocument.id == DocumentChunk.document_id)
            .where(
                KnowledgeDocument.scope_id == scope_id,
                DocumentChunk.chunk_hash.in_(chunk_hashes),
                DocumentChunk.embedding_model == embedding_model,
                DocumentChunk.chunking_version == chunking_version,
            )
        )
        with Session(self._engine) as session:
            return {
                chunk_hash: list(vector)
                for chunk_hash, vector in session.execute(statement).all()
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
        document = KnowledgeDocument(
            id=uuid4(),
            source_id=source.source_id,
            scope_id=source.scope_id,
            version=version,
            source_uri=source.source_uri,
            license=source.license,
            captured_at=source.captured_at,
            content_hash=content_hash,
            embedding_model=embedding_model,
            chunking_version=chunking_version,
        )
        with Session(self._engine) as session, session.begin():
            session.add(document)
            session.flush()
            session.add_all(
                DocumentChunk(
                    id=uuid4(),
                    document_id=document.id,
                    ordinal=ordinal,
                    locator=chunk.locator,
                    text=chunk.text,
                    chunk_hash=chunk.digest,
                    embedding_model=embedding_model,
                    chunking_version=chunking_version,
                    embedding=list(chunk.embedding),
                )
                for ordinal, chunk in enumerate(chunks)
            )

    def search(
        self,
        *,
        scope_id: str,
        query: str,
        query_embedding: Sequence[float],
        embedding_model: str,
        chunking_version: str,
        top_k: int,
    ) -> list[EvidenceChunk]:
        if not 1 <= top_k <= 50:
            raise ValueError("top_k must be between 1 and 50")
        if len(query_embedding) != EMBEDDING_DIMENSIONS:
            raise ValueError("query embedding has an invalid dimension")
        statement = text(
            """
            WITH current_documents AS (
                SELECT DISTINCT ON (scope_id, source_id) id, scope_id, source_id
                FROM documents
                WHERE scope_id = :scope_id
                  AND embedding_model = :embedding_model
                  AND chunking_version = :chunking_version
                ORDER BY scope_id, source_id, created_at DESC, id DESC
            ), semantic AS (
                SELECT c.id, row_number() OVER (
                    ORDER BY c.embedding <=> :query_embedding
                ) AS position
                FROM document_chunks AS c
                JOIN current_documents AS d ON d.id = c.document_id
                WHERE d.scope_id = :scope_id
                  AND c.embedding_model = :embedding_model
                  AND c.chunking_version = :chunking_version
                ORDER BY c.embedding <=> :query_embedding
                LIMIT :candidate_limit
            ), lexical AS (
                SELECT c.id, row_number() OVER (
                    ORDER BY ts_rank_cd(
                        c.search_vector, plainto_tsquery('english', :query)
                    ) DESC
                ) AS position
                FROM document_chunks AS c
                JOIN current_documents AS d ON d.id = c.document_id
                WHERE d.scope_id = :scope_id
                  AND c.embedding_model = :embedding_model
                  AND c.chunking_version = :chunking_version
                  AND c.search_vector @@ plainto_tsquery('english', :query)
                ORDER BY ts_rank_cd(
                    c.search_vector, plainto_tsquery('english', :query)
                ) DESC
                LIMIT :candidate_limit
            ), ranks AS (
                SELECT id, position FROM semantic
                UNION ALL
                SELECT id, position FROM lexical
            ), fused AS (
                SELECT id, sum(1.0 / (60 + position)) AS score
                FROM ranks
                GROUP BY id
            )
            SELECT d.source_id, d.version, c.locator, c.text
            FROM fused AS f
            JOIN document_chunks AS c ON c.id = f.id
            JOIN documents AS d ON d.id = c.document_id
            WHERE d.scope_id = :scope_id
            ORDER BY f.score DESC, c.ordinal ASC
            LIMIT :top_k
            """
        ).bindparams(bindparam("query_embedding", type_=VECTOR(EMBEDDING_DIMENSIONS)))
        with Session(self._engine) as session:
            rows = session.execute(
                statement,
                {
                    "query_embedding": list(query_embedding),
                    "scope_id": scope_id,
                    "embedding_model": embedding_model,
                    "chunking_version": chunking_version,
                    "query": query,
                    "candidate_limit": max(top_k * 4, 20),
                    "top_k": top_k,
                },
            ).all()
        return [EvidenceChunk(*row) for row in rows]
