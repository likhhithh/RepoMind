from __future__ import annotations

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams

from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)

_client: AsyncQdrantClient | None = None

COLLECTIONS = {
    "code_chunks": "repomind_code_chunks",
    "documents": "repomind_documents",
    "summaries": "repomind_summaries",
}


def get_qdrant_client() -> AsyncQdrantClient:
    global _client
    if _client is None:
        settings = get_settings()
        cfg = settings.qdrant
        kwargs: dict = {
            "host": cfg.host,
            "port": cfg.port,
            "timeout": cfg.timeout,
        }
        if cfg.api_key:
            kwargs["api_key"] = cfg.api_key
        if cfg.use_grpc:
            kwargs["grpc_port"] = cfg.grpc_port
            kwargs["prefer_grpc"] = True

        _client = AsyncQdrantClient(**kwargs)
        logger.info("Qdrant client created", host=cfg.host, port=cfg.port)
    return _client


async def ensure_collections(embedding_dim: int = 768) -> None:
    client = get_qdrant_client()
    existing = {c.name for c in await client.get_collections().collections}

    for key, name in COLLECTIONS.items():
        if name not in existing:
            await client.create_collection(
                collection_name=name,
                vectors_config=VectorParams(
                    size=embedding_dim,
                    distance=Distance.COSINE,
                ),
            )
            logger.info("Qdrant collection created", collection=name, dim=embedding_dim)
        else:
            logger.debug("Qdrant collection exists", collection=name)


async def close_qdrant_client() -> None:
    global _client
    if _client is not None:
        await _client.close()
        _client = None
        logger.info("Qdrant client closed")
