from __future__ import annotations

import redis.asyncio as aioredis
from redis.asyncio import Redis
from redis.asyncio.connection import ConnectionPool

from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)

_pool: ConnectionPool | None = None
_client: Redis | None = None


def get_redis_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        settings = get_settings()
        cfg = settings.redis
        _pool = aioredis.ConnectionPool.from_url(
            cfg.url,
            max_connections=cfg.max_connections,
            decode_responses=cfg.decode_responses,
        )
        logger.info("Redis connection pool created", url=cfg.url)
    return _pool


def get_redis_client() -> Redis:
    global _client
    if _client is None:
        pool = get_redis_pool()
        _client = aioredis.Redis(connection_pool=pool)
    return _client


async def close_redis() -> None:
    global _pool, _client
    if _client is not None:
        await _client.aclose()
        _client = None
    if _pool is not None:
        await _pool.aclose()
        _pool = None
    logger.info("Redis connection closed")


async def ping() -> bool:
    try:
        client = get_redis_client()
        return await client.ping()
    except Exception as exc:
        logger.error("Redis ping failed", error=str(exc))
        return False
