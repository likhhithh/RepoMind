"""Unit tests for BM25 retriever."""
from __future__ import annotations

from src.retrieval.bm25.bm25_retriever import BM25Document, BM25Retriever


def _make_docs() -> list[BM25Document]:
    return [
        BM25Document("1", "def authenticate_user(username, password): ...", {"language": "python"}),
        BM25Document("2", "class UserRepository: ...", {"language": "python"}),
        BM25Document("3", "function validateToken(token) { ... }", {"language": "javascript"}),
        BM25Document("4", "SELECT * FROM users WHERE active = true", {"language": "sql"}),
        BM25Document("5", "def calculate_fibonacci(n): return n if n <= 1 else ...", {"language": "python"}),
    ]


class TestBM25Retriever:
    def setup_method(self) -> None:
        self.retriever = BM25Retriever()
        self.retriever.build_index(_make_docs())

    def test_search_returns_results(self) -> None:
        results = self.retriever.search("authenticate user")
        assert len(results) > 0

    def test_most_relevant_first(self) -> None:
        results = self.retriever.search("authenticate user password")
        assert results[0]["doc_id"] == "1"

    def test_metadata_filter(self) -> None:
        results = self.retriever.search("user", metadata_filter={"language": "javascript"})
        assert all(r.get("language") == "javascript" for r in results)

    def test_empty_query_empty_results(self) -> None:
        results = self.retriever.search("")
        assert results == []

    def test_top_k_limit(self) -> None:
        results = self.retriever.search("user", top_k=2)
        assert len(results) <= 2

    def test_no_results_for_unrelated_query(self) -> None:
        results = self.retriever.search("quantum physics semiconductor nanotechnology")
        assert len(results) == 0 or results[0]["score"] < 0.01

    def test_doc_count(self) -> None:
        assert self.retriever.doc_count == 5

    def test_camelcase_tokenization(self) -> None:
        retriever = BM25Retriever()
        docs = [BM25Document("1", "getUserById method", {})]
        retriever.build_index(docs)
        results = retriever.search("get user by id")
        assert len(results) > 0
