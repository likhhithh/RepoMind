from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar

from src.parser.models.code_entity import ParsedFile


class BaseLanguageParser(ABC):
    """Abstract base for all language-specific Tree-sitter parsers."""

    language_name: ClassVar[str] = ""
    supported_extensions: ClassVar[list[str]] = []

    def __init__(self) -> None:
        self._ts_parser = self._build_parser()

    @abstractmethod
    def _build_parser(self) -> object:
        """Return an initialized tree_sitter.Parser."""

    @abstractmethod
    def parse(self, file_path: str, content: str) -> ParsedFile:
        """Parse source code and extract all code entities."""

    def can_parse(self, extension: str) -> bool:
        return extension.lower() in self.supported_extensions

    def _read_source(self, file_path: str) -> str:
        return Path(file_path).read_text(encoding="utf-8", errors="replace")

    def parse_file(self, file_path: str) -> ParsedFile:
        content = self._read_source(file_path)
        return self.parse(file_path, content)
