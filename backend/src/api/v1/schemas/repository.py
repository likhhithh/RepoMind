from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, field_validator


class RepositoryCreate(BaseModel):
    full_name: str = Field(description="GitHub full name: owner/repo OR local path")
    clone_url: str | None = None
    is_local: bool = False
    local_path: str | None = None
    github_token: str | None = None


class RepositoryResponse(BaseModel):
    id: UUID
    name: str
    full_name: str
    description: str | None
    url: str | None
    status: str
    language: str | None
    last_commit_sha: str | None
    last_indexed_at: datetime | None
    total_files: int
    total_functions: int
    total_classes: int
    size_kb: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class IngestionJobResponse(BaseModel):
    id: UUID
    repository_id: UUID
    status: str
    job_type: str
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None
    files_processed: int
    chunks_created: int
    nodes_created: int
    elapsed_seconds: float | None = None

    model_config = {"from_attributes": True}
