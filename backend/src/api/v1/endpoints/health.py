from __future__ import annotations

import time

from fastapi import APIRouter

from src.api.v1.schemas.common import APIResponse
from src.core.logging import get_logger
from src.db.connections.neo4j_conn import verify_connectivity as neo4j_health
from src.db.connections.redis_conn import ping as redis_ping

logger = get_logger(__name__)
router = APIRouter(prefix="/health", tags=["health"])

_start_time = time.time()


@router.get("")
async def health_check() -> APIResponse[dict]:
    return APIResponse(
        data={
            "status": "ok",
            "uptime_seconds": round(time.time() - _start_time, 2),
        }
    )


@router.get("/detailed")
async def detailed_health() -> APIResponse[dict]:
    import asyncio

    checks = await asyncio.gather(
        _check_neo4j(),
        _check_redis(),
        _check_qdrant(),
        return_exceptions=True,
    )

    neo4j_ok, redis_ok, qdrant_ok = [
        c if isinstance(c, bool) else False for c in checks
    ]

    all_ok = all([neo4j_ok, redis_ok, qdrant_ok])

    return APIResponse(
        data={
            "status": "ok" if all_ok else "degraded",
            "services": {
                "neo4j": "ok" if neo4j_ok else "error",
                "redis": "ok" if redis_ok else "error",
                "qdrant": "ok" if qdrant_ok else "error",
            },
            "uptime_seconds": round(time.time() - _start_time, 2),
        }
    )


async def _check_neo4j() -> bool:
    try:
        return await neo4j_health()
    except Exception:
        return False


async def _check_redis() -> bool:
    try:
        return await redis_ping()
    except Exception:
        return False


async def _check_qdrant() -> bool:
    try:
        from src.db.connections.qdrant_conn import get_qdrant_client
        client = get_qdrant_client()
        await client.get_collections()
        return True
    except Exception:
        return False
