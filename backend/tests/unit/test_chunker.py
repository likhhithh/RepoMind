"""Unit tests for code chunker."""
from __future__ import annotations

from src.embeddings.chunking.code_chunker import CodeChunker
from src.parser.models.code_entity import (
    CodeEntity,
    CodeLocation,
    EntityType,
    ParsedFile,
)


def _make_entity(name: str, source: str, etype: EntityType = EntityType.FUNCTION) -> CodeEntity:
    return CodeEntity(
        entity_type=etype,
        name=name,
        qualified_name=name,
        location=CodeLocation(file_path="test.py", start_line=1, end_line=10),
        language="python",
        source_code=source,
        signature=f"def {name}()",
        docstring=f"Docstring for {name}",
    )


class TestCodeChunker:
    def setup_method(self) -> None:
        self.chunker = CodeChunker(max_chars=500, overlap=50)

    def test_chunk_per_entity(self) -> None:
        entities = [
            _make_entity("foo", "def foo(): pass"),
            _make_entity("bar", "def bar(): return 42"),
        ]
        parsed = ParsedFile(
            file_path="test.py",
            language="python",
            content="",
            entities=entities,
        )
        chunks = self.chunker.chunk(parsed, "repo-1")
        assert len(chunks) == 2

    def test_chunk_ids_are_unique(self) -> None:
        entities = [_make_entity(f"func_{i}", f"def func_{i}(): pass") for i in range(5)]
        parsed = ParsedFile(file_path="test.py", language="python", content="", entities=entities)
        chunks = self.chunker.chunk(parsed, "repo-1")
        ids = [c.chunk_id for c in chunks]
        assert len(set(ids)) == len(ids)

    def test_metadata_included(self) -> None:
        entity = _make_entity("my_func", "def my_func(): pass")
        parsed = ParsedFile(file_path="test.py", language="python", content="", entities=[entity])
        chunks = self.chunker.chunk(parsed, "repo-1")
        assert chunks[0].metadata.get("signature") == "def my_func()"
        assert chunks[0].metadata.get("docstring") == "Docstring for my_func"

    def test_text_for_embedding_combines_parts(self) -> None:
        entity = _make_entity("my_func", "def my_func(): pass")
        parsed = ParsedFile(file_path="test.py", language="python", content="", entities=[entity])
        chunks = self.chunker.chunk(parsed, "repo-1")
        text = chunks[0].text_for_embedding
        assert "def my_func()" in text
        assert "Docstring for my_func" in text
        assert "def my_func(): pass" in text

    def test_raw_chunking_for_unparseable_files(self) -> None:
        long_content = "x = 1\n" * 500
        parsed = ParsedFile(file_path="readme.txt", language="text", content=long_content)
        chunks = self.chunker.chunk(parsed, "repo-1")
        assert len(chunks) > 0

    def test_truncates_long_source(self) -> None:
        long_source = "a" * 1000
        entity = _make_entity("big_func", long_source)
        parsed = ParsedFile(file_path="test.py", language="python", content="", entities=[entity])
        chunks = self.chunker.chunk(parsed, "repo-1")
        assert len(chunks[0].content) <= 500
