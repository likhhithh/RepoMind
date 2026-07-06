from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant|system)$")
    content: str


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=10000)
    repository_id: UUID | None = None
    conversation_id: UUID | None = None
    stream: bool = False
    include_sources: bool = True


class ChatSource(BaseModel):
    file: str
    name: str
    line: int
    score: float


class ChatResponse(BaseModel):
    response: str
    conversation_id: UUID | None = None
    intent: str
    retrieved_count: int
    sources: list[ChatSource] = Field(default_factory=list)
    agent_used: str
    tokens_used: int


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    repository_id: UUID | None = None
    language: str | None = None
    chunk_type: str | None = None
    top_k: int = Field(default=10, ge=1, le=50)


class SearchResult(BaseModel):
    chunk_id: str
    file_path: str
    name: str
    qualified_name: str
    language: str
    chunk_type: str
    content: str
    start_line: int
    end_line: int
    score: float
    signature: str = ""
    docstring: str = ""
