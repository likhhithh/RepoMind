from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.core.config import get_settings
from src.core.logging import get_logger
from src.embeddings.storage.qdrant_store import QdrantStore
from src.knowledge_graph.queries.graph_queries import GraphQueryEngine
from src.retrieval.bm25.bm25_retriever import BM25Retriever
from src.retrieval.reranking.cross_encoder import CrossEncoderReranker

logger = get_logger(__name__)


@dataclass
class RetrievalResult:
    chunk_id: str
    file_path: str
    content: str
    name: str
    qualified_name: str
    language: str
    chunk_type: str
    start_line: int
    end_line: int
    score: float
    source: str                       # vector | bm25 | graph
    metadata: dict[str, Any] = field(default_factory=dict)


class HybridRetriever:
    """
    Fuses vector search, BM25, and graph-based retrieval with Reciprocal Rank Fusion
    and optional cross-encoder reranking.
    """

    def __init__(
        self,
        qdrant_store: QdrantStore,
        bm25_retriever: BM25Retriever,
        graph_engine: GraphQueryEngine,
        reranker: CrossEncoderReranker | None = None,
    ) -> None:
        self._vector = qdrant_store
        self._bm25 = bm25_retriever
        self._graph = graph_engine
        self._reranker = reranker
        self._settings = get_settings().retrieval

    async def retrieve(
        self,
        query: str,
        repository_id: str | None = None,
        top_k: int | None = None,
        filters: dict[str, Any] | None = None,
        use_graph: bool = True,
    ) -> list[RetrievalResult]:
        k = top_k or self._settings.top_k
        alpha = self._settings.hybrid_alpha

        qdrant_filter = {"repository_id": repository_id} if repository_id else None
        if filters:
            qdrant_filter = {**(qdrant_filter or {}), **filters}

        # Run vector + BM25 in parallel
        import asyncio
        vector_hits, bm25_raw = await asyncio.gather(
            self._vector.search(query, top_k=k, filters=qdrant_filter),
            asyncio.to_thread(
                self._bm25.search,
                query,
                k,
                {"repository_id": repository_id} if repository_id else None,
            ),
        )

        graph_hits: list[dict[str, Any]] = []
        if use_graph:
            graph_hits = await self._graph.find_similar_functions(query, limit=k // 2)

        fused = self._rrf_fusion(vector_hits, bm25_raw, graph_hits, alpha=alpha)

        results = [self._to_result(h) for h in fused[:k]]

        if self._reranker and self._settings.enable_reranking and results:
            results = await self._reranker.rerank(query, results, self._settings.reranker_top_k)

        return results

    def _rrf_fusion(
        self,
        vector_hits: list[dict[str, Any]],
        bm25_hits: list[dict[str, Any]],
        graph_hits: list[dict[str, Any]],
        alpha: float = 0.6,
        k: int = 60,
    ) -> list[dict[str, Any]]:
        """Reciprocal Rank Fusion across three result lists."""
        scores: dict[str, float] = {}
        docs: dict[str, dict[str, Any]] = {}

        def add_hits(hits: list[dict[str, Any]], weight: float) -> None:
            for rank, hit in enumerate(hits):
                doc_id = hit.get("chunk_id") or hit.get("id") or str(rank)
                rrf_score = weight / (k + rank + 1)
                scores[doc_id] = scores.get(doc_id, 0.0) + rrf_score
                if doc_id not in docs:
                    docs[doc_id] = hit

        add_hits(vector_hits, alpha)
        add_hits(bm25_hits, 1 - alpha)
        add_hits(graph_hits, 0.3)

        for doc_id, score in scores.items():
            docs[doc_id]["_fused_score"] = score

        return sorted(docs.values(), key=lambda x: x.get("_fused_score", 0), reverse=True)

    def _to_result(self, hit: dict[str, Any]) -> RetrievalResult:
        return RetrievalResult(
            chunk_id=hit.get("chunk_id") or hit.get("id", ""),
            file_path=hit.get("file_path", ""),
            content=hit.get("content", ""),
            name=hit.get("name", ""),
            qualified_name=hit.get("qualified_name", ""),
            language=hit.get("language", ""),
            chunk_type=hit.get("chunk_type", ""),
            start_line=hit.get("start_line", 0),
            end_line=hit.get("end_line", 0),
            score=hit.get("_fused_score", hit.get("score", 0.0)),
            source=hit.get("_source", "vector"),
            metadata={
                "signature": hit.get("signature", ""),
                "docstring": hit.get("docstring", ""),
            },
        )
