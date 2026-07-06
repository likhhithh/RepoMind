from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.parser.models.code_entity import EntityType, ParsedFile


@dataclass
class CodeChunk:
    chunk_id: str
    repository_id: str
    file_path: str
    language: str
    content: str
    chunk_type: str     # function | class | method | file_header | comment
    name: str = ""
    qualified_name: str = ""
    start_line: int = 0
    end_line: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def text_for_embedding(self) -> str:
        """Combine signature + docstring + code for richer embeddings."""
        parts: list[str] = []
        if self.metadata.get("signature"):
            parts.append(self.metadata["signature"])
        if self.metadata.get("docstring"):
            parts.append(self.metadata["docstring"])
        parts.append(self.content)
        return "\n".join(p for p in parts if p)


class CodeChunker:
    """Converts ParsedFile into embeddable chunks."""

    def __init__(self, max_chars: int = 2000, overlap: int = 200) -> None:
        self._max_chars = max_chars
        self._overlap = overlap

    def chunk(self, parsed: ParsedFile, repository_id: str) -> list[CodeChunk]:
        chunks: list[CodeChunk] = []

        # One chunk per extracted entity (function / class / method)
        for entity in parsed.entities:
            content = entity.source_code
            if len(content) > self._max_chars:
                content = content[: self._max_chars]

            chunk_id = f"{repository_id}::{entity.node_id}"
            chunks.append(
                CodeChunk(
                    chunk_id=chunk_id,
                    repository_id=repository_id,
                    file_path=entity.location.file_path,
                    language=entity.language,
                    content=content,
                    chunk_type=entity.entity_type.value,
                    name=entity.name,
                    qualified_name=entity.qualified_name,
                    start_line=entity.location.start_line,
                    end_line=entity.location.end_line,
                    metadata={
                        "signature": entity.signature,
                        "docstring": entity.docstring,
                        "decorators": entity.decorators,
                        "is_async": entity.is_async,
                        "return_type": entity.return_type,
                        "base_classes": entity.base_classes,
                    },
                )
            )

        # For files with no parseable entities, chunk the raw text
        if not chunks and parsed.content:
            for i, sub in enumerate(self._sliding_window(parsed.content)):
                chunks.append(
                    CodeChunk(
                        chunk_id=f"{repository_id}::{parsed.file_path}::chunk_{i}",
                        repository_id=repository_id,
                        file_path=parsed.file_path,
                        language=parsed.language,
                        content=sub,
                        chunk_type="raw",
                        start_line=0,
                        end_line=0,
                    )
                )

        return chunks

    def _sliding_window(self, text: str) -> list[str]:
        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + self._max_chars, len(text))
            chunks.append(text[start:end])
            start += self._max_chars - self._overlap
            if start >= len(text):
                break
        return chunks
