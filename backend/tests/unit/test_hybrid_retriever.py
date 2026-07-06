"""Unit tests for hybrid retrieval with mocked dependencies."""
from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.retrieval.hybrid.hybrid_retriever import HybridRetriever, RetrievalResult


def _make_vector_hit(name: str, score: float) -> dict[str, Any]:
    return {
        "chunk_id": f"chunk_{name}",
        "file_path": f"src/{name}.py",
        "content": f"def {name}(): pass",
        "name": name,
        "qualified_name": name,
        "language": "python",
        "chunk_type": "function",
        "start_line": 1,
        "end_line": 5,
        "score": score,
        "signature": f"def {name}()",
        "docstring": "",
        "repository_id": "repo-1",
    }


@pytest.mark.asyncio
class TestHybridRetriever:
    async def test_returns_results(self) -> None:
        mock_vector = AsyncMock()
        mock_vector.search.return_value = [_make_vector_hit("alpha", 0.9)]

        mock_bm25 = MagicMock()
        mock_bm25.search.return_value = []

        mock_graph = AsyncMock()
        mock_graph.find_similar_functions.return_value = []

        retriever = HybridRetriever(
            qdrant_store=mock_vector,
            bm25_retriever=mock_bm25,
            graph_engine=mock_graph,
        )

        results = await retriever.retrieve(query="alpha function", use_graph=False)
        assert len(results) > 0
        assert results[0].name == "alpha"

    async def test_rrf_fusion_merges_results(self) -> None:
        mock_vector = AsyncMock()
        mock_vector.search.return_value = [_make_vector_hit("alpha", 0.9), _make_vector_hit("beta", 0.7)]

        mock_bm25 = MagicMock()
        mock_bm25.search.return_value = [
            {"chunk_id": "chunk_gamma", "name": "gamma", "score": 5.0,
             "file_path": "gamma.py", "content": "", "qualified_name": "gamma",
             "language": "python", "chunk_type": "function", "start_line": 1, "end_line": 3}
        ]

        mock_graph = AsyncMock()
        mock_graph.find_similar_functions.return_value = []

        retriever = HybridRetriever(
            qdrant_store=mock_vector,
            bm25_retriever=mock_bm25,
            graph_engine=mock_graph,
        )

        results = await retriever.retrieve(query="function", use_graph=False)
        names = [r.name for r in results]
        assert "alpha" in names
        assert "beta" in names
        assert "gamma" in names

    async def test_result_conversion(self) -> None:
        mock_vector = AsyncMock()
        hit = _make_vector_hit("test_func", 0.85)
        mock_vector.search.return_value = [hit]

        mock_bm25 = MagicMock()
        mock_bm25.search.return_value = []

        mock_graph = AsyncMock()
        mock_graph.find_similar_functions.return_value = []

        retriever = HybridRetriever(
            qdrant_store=mock_vector,
            bm25_retriever=mock_bm25,
            graph_engine=mock_graph,
        )

        results = await retriever.retrieve(query="test", use_graph=False)
        r = results[0]
        assert isinstance(r, RetrievalResult)
        assert r.file_path == "src/test_func.py"
        assert r.language == "python"
