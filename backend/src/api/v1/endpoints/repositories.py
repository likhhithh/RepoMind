from __future__ import annotations

import asyncio
import uuid
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.v1.schemas.common import APIResponse
from src.api.v1.schemas.repository import IngestionJobResponse, RepositoryCreate, RepositoryResponse
from src.core.logging import get_logger
from src.db.connections.postgres import get_db_session
from src.db.models.repository import IngestionJob, Repository
from src.ingestion.github.github_ingester import GitHubIngester
from src.ingestion.pipeline.ingestion_pipeline import IngestionPipeline
from sqlalchemy import select

logger = get_logger(__name__)
router = APIRouter(prefix="/repositories", tags=["repositories"])

DBSession = Annotated[AsyncSession, Depends(get_db_session)]


@router.post("", response_model=APIResponse[RepositoryResponse], status_code=status.HTTP_201_CREATED)
async def create_repository(
    payload: RepositoryCreate,
    background_tasks: BackgroundTasks,
    db: DBSession,
) -> APIResponse[RepositoryResponse]:
    # Check for duplicate
    result = await db.execute(
        select(Repository).where(Repository.full_name == payload.full_name)
    )
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Repository already exists")

    repo = Repository(
        id=uuid.uuid4(),
        name=payload.full_name.split("/")[-1],
        full_name=payload.full_name,
        clone_url=payload.clone_url,
        local_path=payload.local_path,
        status="pending",
    )
    db.add(repo)
    await db.flush()

    job = IngestionJob(
        id=uuid.uuid4(),
        repository_id=repo.id,
        status="pending",
        job_type="full",
    )
    db.add(job)
    await db.commit()
    await db.refresh(repo)

    background_tasks.add_task(_run_ingestion, str(repo.id), str(job.id), payload)
    logger.info("Repository created", repo_id=str(repo.id), full_name=payload.full_name)

    return APIResponse(data=RepositoryResponse.model_validate(repo))


@router.get("", response_model=APIResponse[list[RepositoryResponse]])
async def list_repositories(db: DBSession) -> APIResponse[list[RepositoryResponse]]:
    result = await db.execute(select(Repository).order_by(Repository.created_at.desc()))
    repos = result.scalars().all()
    return APIResponse(data=[RepositoryResponse.model_validate(r) for r in repos])


@router.get("/{repo_id}", response_model=APIResponse[RepositoryResponse])
async def get_repository(repo_id: UUID, db: DBSession) -> APIResponse[RepositoryResponse]:
    result = await db.execute(select(Repository).where(Repository.id == repo_id))
    repo = result.scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return APIResponse(data=RepositoryResponse.model_validate(repo))


@router.delete("/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_repository(repo_id: UUID, db: DBSession) -> None:
    result = await db.execute(select(Repository).where(Repository.id == repo_id))
    repo = result.scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    await db.delete(repo)
    await db.commit()


@router.post("/{repo_id}/reindex", response_model=APIResponse[IngestionJobResponse])
async def reindex_repository(
    repo_id: UUID,
    background_tasks: BackgroundTasks,
    db: DBSession,
) -> APIResponse[IngestionJobResponse]:
    result = await db.execute(select(Repository).where(Repository.id == repo_id))
    repo = result.scalar_one_or_none()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    job = IngestionJob(
        id=uuid.uuid4(),
        repository_id=repo.id,
        status="pending",
        job_type="full",
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    payload = RepositoryCreate(
        full_name=repo.full_name,
        clone_url=repo.clone_url,
        local_path=repo.local_path,
        is_local=bool(repo.local_path),
    )
    background_tasks.add_task(_run_ingestion, str(repo.id), str(job.id), payload)

    return APIResponse(data=IngestionJobResponse.model_validate(job))


@router.get("/{repo_id}/jobs", response_model=APIResponse[list[IngestionJobResponse]])
async def list_jobs(repo_id: UUID, db: DBSession) -> APIResponse[list[IngestionJobResponse]]:
    result = await db.execute(
        select(IngestionJob)
        .where(IngestionJob.repository_id == repo_id)
        .order_by(IngestionJob.created_at.desc())
        .limit(10)
    )
    jobs = result.scalars().all()
    return APIResponse(data=[IngestionJobResponse.model_validate(j) for j in jobs])


async def _run_ingestion(
    repo_id: str,
    job_id: str,
    payload: RepositoryCreate,
) -> None:
    """Background task: clone/pull then run ingestion pipeline."""
    from datetime import datetime, timezone

    from src.db.connections.postgres import get_session_factory
    from sqlalchemy import update

    factory = get_session_factory()

    async with factory() as db:
        try:
            await db.execute(
                update(IngestionJob)
                .where(IngestionJob.id == uuid.UUID(job_id))
                .values(status="running", started_at=datetime.now(timezone.utc))
            )
            await db.execute(
                update(Repository)
                .where(Repository.id == uuid.UUID(repo_id))
                .values(status="indexing")
            )
            await db.commit()

            repo_path: str
            if payload.is_local and payload.local_path:
                repo_path = payload.local_path
            else:
                ingester = GitHubIngester()
                local_path = await ingester.clone_or_pull(
                    payload.clone_url or f"https://github.com/{payload.full_name}.git",
                    payload.full_name,
                )
                repo_path = str(local_path)

            pipeline = IngestionPipeline()
            result = await pipeline.ingest_repository(repo_path, repo_id)

            await db.execute(
                update(IngestionJob)
                .where(IngestionJob.id == uuid.UUID(job_id))
                .values(
                    status="completed",
                    completed_at=datetime.now(timezone.utc),
                    files_processed=result.files_processed,
                )
            )
            await db.execute(
                update(Repository)
                .where(Repository.id == uuid.UUID(repo_id))
                .values(
                    status="ready",
                    total_files=result.files_processed,
                    last_indexed_at=datetime.now(timezone.utc),
                )
            )
            await db.commit()
            logger.info("Ingestion completed", repo_id=repo_id)

        except Exception as exc:
            logger.error("Ingestion failed", repo_id=repo_id, error=str(exc))
            await db.execute(
                update(IngestionJob)
                .where(IngestionJob.id == uuid.UUID(job_id))
                .values(status="failed", error_message=str(exc))
            )
            await db.execute(
                update(Repository)
                .where(Repository.id == uuid.UUID(repo_id))
                .values(status="error")
            )
            await db.commit()
