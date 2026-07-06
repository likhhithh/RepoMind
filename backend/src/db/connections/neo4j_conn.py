from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from neo4j import AsyncDriver, AsyncGraphDatabase, AsyncSession

from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)

_driver: AsyncDriver | None = None


def get_driver() -> AsyncDriver:
    global _driver
    if _driver is None:
        settings = get_settings()
        cfg = settings.neo4j
        _driver = AsyncGraphDatabase.driver(
            cfg.uri,
            auth=(cfg.user, cfg.password),
            max_connection_pool_size=cfg.max_connection_pool_size,
            connection_timeout=cfg.connection_timeout,
        )
        logger.info("Neo4j driver created", uri=cfg.uri, database=cfg.database)
    return _driver


@asynccontextmanager
async def get_neo4j_session() -> AsyncGenerator[AsyncSession, None]:
    settings = get_settings()
    driver = get_driver()
    session = driver.session(database=settings.neo4j.database)
    try:
        yield session
    finally:
        await session.close()


async def run_query(
    cypher: str,
    parameters: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    async with get_neo4j_session() as session:
        result = await session.run(cypher, parameters or {})
        return [record.data() async for record in result]


async def run_write_query(
    cypher: str,
    parameters: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    async with get_neo4j_session() as session:
        result = await session.execute_write(
            lambda tx: tx.run(cypher, parameters or {})
        )
        return [record.data() async for record in result]


async def close_driver() -> None:
    global _driver
    if _driver is not None:
        await _driver.close()
        _driver = None
        logger.info("Neo4j driver closed")


async def verify_connectivity() -> bool:
    try:
        driver = get_driver()
        await driver.verify_connectivity()
        return True
    except Exception as exc:
        logger.error("Neo4j connectivity check failed", error=str(exc))
        return False
