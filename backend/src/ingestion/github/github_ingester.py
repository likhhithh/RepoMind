from __future__ import annotations

import asyncio
import shutil
from pathlib import Path

import git
from git import Repo

from src.core.config import get_settings
from src.core.exceptions import IngestionError
from src.core.logging import get_logger

logger = get_logger(__name__)


class GitHubIngester:
    """Clones, pulls, and manages git repositories on disk."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._base_path = Path(self._settings.ingestion.repos_base_path)
        self._base_path.mkdir(parents=True, exist_ok=True)

    def _repo_dir(self, full_name: str) -> Path:
        safe = full_name.replace("/", "__")
        return self._base_path / safe

    async def clone_or_pull(self, clone_url: str, full_name: str) -> Path:
        """Clone if not present; pull if already cloned. Returns local path."""
        repo_dir = self._repo_dir(full_name)

        if repo_dir.exists():
            return await self._pull(repo_dir, full_name)
        return await self._clone(clone_url, repo_dir, full_name)

    async def _clone(self, clone_url: str, target: Path, full_name: str) -> Path:
        logger.info("Cloning repository", full_name=full_name, target=str(target))
        token = self._settings.ingestion.github_token
        authenticated_url = clone_url
        if token and clone_url.startswith("https://"):
            authenticated_url = clone_url.replace(
                "https://", f"https://{token}@"
            )

        try:
            await asyncio.to_thread(
                Repo.clone_from,
                authenticated_url,
                str(target),
                depth=1,
                single_branch=True,
            )
            logger.info("Clone complete", full_name=full_name)
            return target
        except git.GitCommandError as exc:
            raise IngestionError(
                f"Failed to clone {full_name}: {exc}",
                details={"clone_url": clone_url},
            ) from exc

    async def _pull(self, repo_dir: Path, full_name: str) -> Path:
        logger.info("Pulling repository", full_name=full_name)
        try:
            repo = await asyncio.to_thread(Repo, str(repo_dir))
            origin = repo.remotes.origin
            await asyncio.to_thread(origin.pull)
            logger.info("Pull complete", full_name=full_name)
            return repo_dir
        except git.GitCommandError as exc:
            raise IngestionError(
                f"Failed to pull {full_name}: {exc}",
            ) from exc

    async def get_changed_files(
        self, full_name: str, since_sha: str | None = None
    ) -> list[tuple[str, str]]:
        """Return list of (file_path, change_type) since a given commit SHA."""
        repo_dir = self._repo_dir(full_name)
        if not repo_dir.exists():
            return []
        try:
            repo = await asyncio.to_thread(Repo, str(repo_dir))
            if not since_sha:
                return []
            diff = await asyncio.to_thread(repo.git.diff, "--name-status", since_sha, "HEAD")
            changes: list[tuple[str, str]] = []
            for line in diff.strip().splitlines():
                parts = line.split("\t", 1)
                if len(parts) == 2:
                    status, path = parts
                    change_type = {"A": "added", "M": "modified", "D": "deleted"}.get(
                        status[0], "modified"
                    )
                    changes.append((path, change_type))
            return changes
        except Exception as exc:
            logger.warning("Failed to get changed files", error=str(exc))
            return []

    def get_current_sha(self, full_name: str) -> str | None:
        repo_dir = self._repo_dir(full_name)
        if not repo_dir.exists():
            return None
        try:
            repo = Repo(str(repo_dir))
            return repo.head.commit.hexsha
        except Exception:
            return None

    async def delete_repository(self, full_name: str) -> None:
        repo_dir = self._repo_dir(full_name)
        if repo_dir.exists():
            await asyncio.to_thread(shutil.rmtree, str(repo_dir))
            logger.info("Repository deleted from disk", full_name=full_name)
