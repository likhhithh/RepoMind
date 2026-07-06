from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from prometheus_client import make_asgi_app

from src.api.v1.endpoints import chat, graph, health, repositories
from src.api.v1.middleware.exception_handler import (
    repomind_exception_handler,
    unhandled_exception_handler,
)
from src.core.config import get_settings
from src.core.exceptions import RepoMindError
from src.core.logging import get_logger, setup_logging
from src.db.connections.neo4j_conn import close_driver
from src.db.connections.postgres import close_engine
from src.db.connections.qdrant_conn import close_qdrant_client, ensure_collections
from src.db.connections.redis_conn import close_redis
from src.embeddings.models.provider_factory import get_embedding_provider
from src.knowledge_graph.builders.graph_builder import GraphBuilder

settings = get_settings()
setup_logging(
    level=settings.logging.level,
    format=settings.logging.format,
    log_file=settings.logging.file,
)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("RepoMind starting up", env=settings.app.env)

    # Initialize Qdrant collections
    try:
        provider = get_embedding_provider()
        await ensure_collections(provider.dimension)
    except Exception as exc:
        logger.warning("Qdrant initialization failed — continuing", error=str(exc))

    # Initialize Neo4j schema
    try:
        builder = GraphBuilder()
        await builder.setup_schema()
    except Exception as exc:
        logger.warning("Neo4j schema setup failed — continuing", error=str(exc))

    logger.info("RepoMind startup complete")
    yield

    logger.info("RepoMind shutting down")
    await close_engine()
    await close_driver()
    await close_qdrant_client()
    await close_redis()
    logger.info("RepoMind shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="RepoMind API",
        description="Production-grade AI Software Engineer Platform",
        version="0.1.0",
        openapi_url=f"{settings.app.api_v1_prefix}/openapi.json",
        docs_url=f"{settings.app.api_v1_prefix}/docs",
        redoc_url=f"{settings.app.api_v1_prefix}/redoc",
        lifespan=lifespan,
    )

    # Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors.origins,
        allow_credentials=settings.cors.allow_credentials,
        allow_methods=settings.cors.allow_methods,
        allow_headers=settings.cors.allow_headers,
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Exception handlers
    app.add_exception_handler(RepoMindError, repomind_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    # Routes
    prefix = settings.app.api_v1_prefix
    app.include_router(health.router, prefix=prefix)
    app.include_router(repositories.router, prefix=prefix)
    app.include_router(chat.router, prefix=prefix)
    app.include_router(graph.router, prefix=prefix)

    # Prometheus metrics endpoint
    if settings.monitoring.prometheus_enabled:
        metrics_app = make_asgi_app()
        app.mount("/metrics", metrics_app)

    @app.get("/")
    async def root() -> dict[str, Any]:
        return {
            "name": "RepoMind API",
            "version": "0.1.0",
            "docs": f"{prefix}/docs",
            "status": "running",
        }

    return app


app = create_app()
