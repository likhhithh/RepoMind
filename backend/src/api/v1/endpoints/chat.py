from __future__ import annotations

import json
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from src.api.v1.schemas.chat import ChatRequest, ChatResponse, SearchRequest, SearchResult
from src.api.v1.schemas.common import APIResponse
from src.core.logging import get_logger
from src.embeddings.storage.qdrant_store import QdrantStore
from src.knowledge_graph.queries.graph_queries import GraphQueryEngine
from src.retrieval.bm25.bm25_retriever import BM25Retriever
from src.retrieval.hybrid.hybrid_retriever import HybridRetriever

logger = get_logger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


def get_retriever() -> HybridRetriever:
    return HybridRetriever(
        qdrant_store=QdrantStore(),
        bm25_retriever=BM25Retriever(),
        graph_engine=GraphQueryEngine(),
    )


RetrieverDep = Annotated[HybridRetriever, Depends(get_retriever)]


@router.post("", response_model=APIResponse[ChatResponse])
async def chat(
    payload: ChatRequest,
    retriever: RetrieverDep,
) -> APIResponse[ChatResponse] | StreamingResponse:
    from src.agents.orchestrator.agent_orchestrator import AgentOrchestrator

    orchestrator = AgentOrchestrator(retriever)

    if payload.stream:
        async def event_stream():
            result = await orchestrator.process(
                query=payload.query,
                repository_id=str(payload.repository_id) if payload.repository_id else None,
                stream=True,
            )
            async for chunk in result:
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    result = await orchestrator.process(
        query=payload.query,
        repository_id=str(payload.repository_id) if payload.repository_id else None,
        stream=False,
    )

    return APIResponse(
        data=ChatResponse(
            response=result["response"],
            intent=result["intent"],
            retrieved_count=result["retrieved_count"],
            sources=result["sources"],
            agent_used=result["agent_used"],
            tokens_used=result["tokens_used"],
        )
    )


@router.post("/search", response_model=APIResponse[list[SearchResult]])
async def search(
    payload: SearchRequest,
    retriever: RetrieverDep,
) -> APIResponse[list[SearchResult]]:
    filters: dict = {}
    if payload.language:
        filters["language"] = payload.language
    if payload.chunk_type:
        filters["chunk_type"] = payload.chunk_type

    results = await retriever.retrieve(
        query=payload.query,
        repository_id=str(payload.repository_id) if payload.repository_id else None,
        top_k=payload.top_k,
        filters=filters or None,
        use_graph=True,
    )

    return APIResponse(
        data=[
            SearchResult(
                chunk_id=r.chunk_id,
                file_path=r.file_path,
                name=r.name,
                qualified_name=r.qualified_name,
                language=r.language,
                chunk_type=r.chunk_type,
                content=r.content,
                start_line=r.start_line,
                end_line=r.end_line,
                score=r.score,
                signature=r.metadata.get("signature", ""),
                docstring=r.metadata.get("docstring", ""),
            )
            for r in results
        ]
    )
