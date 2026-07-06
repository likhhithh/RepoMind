from __future__ import annotations

import asyncio
import hashlib
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import aiofiles

from src.core.config import get_settings
from src.core.logging import get_logger
from src.parser.extractors.language_registry import LanguageRegistry
from src.parser.models.code_entity import ParsedFile

logger = get_logger(__name__)


@dataclass
class IngestionResult:
    repository_id: str
    files_processed: int = 0
    files_skipped: int = 0
    files_errored: int = 0
    entities_extracted: int = 0
    elapsed_seconds: float = 0.0
    errors: list[str] = field(default_factory=list)


@dataclass
class FileChange:
    path: str
    change_type: str  # added | modified | deleted
    content_hash: str = ""


class IngestionPipeline:
    """Orchestrates file scanning, parsing, embedding, and graph building."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._registry = LanguageRegistry()

    async def ingest_repository(
        self,
        repo_path: str,
        repository_id: str,
        incremental: bool = False,
        known_hashes: dict[str, str] | None = None,
    ) -> IngestionResult:
        start = time.perf_counter()
        result = IngestionResult(repository_id=repository_id)
        known = known_hashes or {}

        files = self._scan_files(repo_path)
        logger.info("Scanning repository", path=repo_path, file_count=len(files))

        tasks = []
        for file_path in files:
            tasks.append(self._process_file(file_path, repo_path, repository_id, known, result))

        await asyncio.gather(*tasks, return_exceptions=True)

        result.elapsed_seconds = time.perf_counter() - start
        logger.info(
            "Ingestion complete",
            repository_id=repository_id,
            files_processed=result.files_processed,
            files_skipped=result.files_skipped,
            errors=len(result.errors),
            elapsed=f"{result.elapsed_seconds:.2f}s",
        )
        return result

    def _scan_files(self, repo_path: str) -> list[str]:
        cfg = self._settings.ingestion
        root = Path(repo_path)
        files: list[str] = []

        for path in root.rglob("*"):
            if not path.is_file():
                continue
            parts = set(path.relative_to(root).parts)
            if parts & set(cfg.ignored_dirs):
                continue
            if path.suffix.lower() in cfg.ignored_extensions:
                continue
            size_kb = path.stat().st_size / 1024
            if size_kb > cfg.max_file_size_kb:
                continue
            if self._registry.supports(str(path)):
                files.append(str(path))

        return files

    async def _process_file(
        self,
        file_path: str,
        repo_root: str,
        repository_id: str,
        known_hashes: dict[str, str],
        result: IngestionResult,
    ) -> None:
        try:
            async with aiofiles.open(file_path, encoding="utf-8", errors="replace") as f:
                content = await f.read()

            content_hash = hashlib.sha256(content.encode()).hexdigest()
            rel_path = str(Path(file_path).relative_to(repo_root))

            if known_hashes.get(rel_path) == content_hash:
                result.files_skipped += 1
                return

            parser = self._registry.get_parser(file_path)
            if not parser:
                result.files_skipped += 1
                return

            parsed: ParsedFile = parser.parse(file_path, content)
            result.files_processed += 1
            result.entities_extracted += len(parsed.entities)

            # Downstream steps (embedding + graph) are dispatched via events
            # to keep this pipeline decoupled.
            await self._dispatch_parsed_file(parsed, repository_id, content_hash)

        except Exception as exc:
            result.files_errored += 1
            result.errors.append(f"{file_path}: {exc}")
            logger.warning("File processing error", path=file_path, error=str(exc))

    async def _dispatch_parsed_file(
        self,
        parsed: ParsedFile,
        repository_id: str,
        content_hash: str,
    ) -> None:
        """Publish parsed file for embedding and graph pipeline stages."""
        # This is a hook point — in production this would publish to an internal
        # event bus (Redis Streams / asyncio.Queue). Concrete implementations
        # inject their own handlers via DI.
        pass
