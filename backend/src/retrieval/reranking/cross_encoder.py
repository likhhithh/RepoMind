from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import numpy as np

from src.core.config import get_settings
from src.core.logging import get_logger

if TYPE_CHECKING:
    from src.retrieval.hybrid.hybrid_retriever import RetrievalResult

logger = get_logger(__name__)


class CrossEncoderReranker:
    """Cross-encoder reranker for improved result relevance."""

    def __init__(self) -> None:
        self._model_name = get_settings().retrieval.reranker_model
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder
            logger.info("Loading cross-encoder", model=self._model_name)
            self._model = CrossEncoder(self._model_name)
        return self._model

    async def rerank(
        self,
        query: str,
        results: list[RetrievalResult],
        top_k: int,
    ) -> list[RetrievalResult]:
        if not results:
            return results

        model = self._get_model()
        pairs = [(query, r.content or r.metadata.get("signature", "")) for r in results]

        scores: np.ndarray = await asyncio.to_thread(model.predict, pairs)

        ranked = sorted(
            zip(scores.tolist(), results),
            key=lambda x: x[0],
            reverse=True,
        )

        for score, result in ranked:
            result.score = float(score)

        return [r for _, r in ranked[:top_k]]
