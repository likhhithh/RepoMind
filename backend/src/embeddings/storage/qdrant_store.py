from __future__ import annotations

import uuid
from typing import Any

from qdrant_client.models import (
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    SearchParams,
)

from src.core.logging import get_logger
from src.db.connections.qdrant_conn import COLLECTIONS, get_qdrant_client
from src.embeddings.chunking.code_chunker import CodeChunk
from src.embeddings.models.provider_factory import get_embedding_provider

logger = get_logger(__name__)

COLLECTION = COLLECTIONS["code_chunks"]


class QdrantStore:
    """Stores and retrieves code chunk embeddings from Qdrant."""

    async def index_chunks(self, chunks: list[CodeChunk]) -> None:
        if not chunks:
            return

        provider = get_embedding_provider()
        client = get_qdrant_client()

        texts = [c.text_for_embedding for c in chunks]
        vectors = await provider.embed_texts(texts)

        points = [
            PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_DNS, c.chunk_id)),
                vector=vec,
                payload={
                    "chunk_id": c.chunk_id,
                    "repository_id": c.repository_id,
                    "file_path": c.file_path,
                    "language": c.language,
                    "chunk_type": c.chunk_type,
                    "name": c.name,
                    "qualified_name": c.qualified_name,
                    "start_line": c.start_line,
                    "end_line": c.end_line,
                    "content": c.content[:500],
                    **c.metadata,
                },
            )
            for c, vec in zip(chunks, vectors)
        ]

        await client.upsert(collection_name=COLLECTION, points=points)
        logger.debug("Indexed chunks", count=len(points), collection=COLLECTION)

    async def search(
        self,
        query: str,
        top_k: int = 20,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        provider = get_embedding_provider()
        client = get_qdrant_client()

        query_vector = await provider.embed_text(query)

        qdrant_filter: Filter | None = None
        if filters:
            conditions = [
                FieldCondition(key=k, match=MatchValue(value=v))
                for k, v in filters.items()
                if v is not None
            ]
            if conditions:
                qdrant_filter = Filter(must=conditions)

        results = await client.search(
            collection_name=COLLECTION,
            query_vector=query_vector,
            limit=top_k,
            query_filter=qdrant_filter,
            with_payload=True,
            search_params=SearchParams(hnsw_ef=128, exact=False),
        )

        return [
            {
                "score": hit.score,
                "chunk_id": hit.payload.get("chunk_id"),
                "file_path": hit.payload.get("file_path"),
                "language": hit.payload.get("language"),
                "chunk_type": hit.payload.get("chunk_type"),
                "name": hit.payload.get("name"),
                "qualified_name": hit.payload.get("qualified_name"),
                "content": hit.payload.get("content"),
                "start_line": hit.payload.get("start_line"),
                "end_line": hit.payload.get("end_line"),
                "signature": hit.payload.get("signature"),
                "docstring": hit.payload.get("docstring"),
                "repository_id": hit.payload.get("repository_id"),
            }
            for hit in results
        ]

    async def delete_repository(self, repository_id: str) -> None:
        client = get_qdrant_client()
        await client.delete(
            collection_name=COLLECTION,
            points_selector=Filter(
                must=[FieldCondition(key="repository_id", match=MatchValue(value=repository_id))]
            ),
        )
        logger.info("Deleted repository from Qdrant", repository_id=repository_id)
