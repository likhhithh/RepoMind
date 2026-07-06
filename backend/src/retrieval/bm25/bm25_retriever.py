from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from rank_bm25 import BM25Okapi

from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class BM25Document:
    doc_id: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)


class BM25Retriever:
    """In-memory BM25 index for keyword-based code retrieval."""

    def __init__(self) -> None:
        cfg = get_settings().retrieval
        self._k1 = cfg.bm25_k1
        self._b = cfg.bm25_b
        self._docs: list[BM25Document] = []
        self._index: BM25Okapi | None = None

    def _tokenize(self, text: str) -> list[str]:
        # Split on non-alphanumeric chars + camelCase splitting
        text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
        tokens = re.findall(r"[a-zA-Z0-9_]+", text.lower())
        return [t for t in tokens if len(t) > 1]

    def build_index(self, documents: list[BM25Document]) -> None:
        self._docs = documents
        corpus = [self._tokenize(d.content) for d in documents]
        self._index = BM25Okapi(corpus, k1=self._k1, b=self._b)
        logger.info("BM25 index built", doc_count=len(documents))

    def search(
        self,
        query: str,
        top_k: int = 20,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        if not self._index or not self._docs:
            return []

        tokens = self._tokenize(query)
        scores = self._index.get_scores(tokens)

        results: list[dict[str, Any]] = []
        for idx, score in enumerate(scores):
            if score <= 0:
                continue
            doc = self._docs[idx]
            if metadata_filter:
                if not all(doc.metadata.get(k) == v for k, v in metadata_filter.items()):
                    continue
            results.append({"doc_id": doc.doc_id, "score": float(score), **doc.metadata})

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

    def add_documents(self, documents: list[BM25Document]) -> None:
        self._docs.extend(documents)
        corpus = [self._tokenize(d.content) for d in self._docs]
        self._index = BM25Okapi(corpus, k1=self._k1, b=self._b)

    @property
    def doc_count(self) -> int:
        return len(self._docs)
