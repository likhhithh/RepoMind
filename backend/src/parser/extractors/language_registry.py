from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from src.parser.languages.base_parser import BaseLanguageParser
from src.parser.languages.go_parser import GoParser
from src.parser.languages.javascript_parser import JavaScriptParser
from src.parser.languages.python_parser import PythonParser
from src.parser.languages.rust_parser import RustParser
from src.parser.languages.typescript_parser import TypeScriptParser


class LanguageRegistry:
    """Maps file extensions to language parsers. Thread-safe singleton."""

    _instance: ClassVar[LanguageRegistry | None] = None
    _parsers: dict[str, BaseLanguageParser]

    def __new__(cls) -> LanguageRegistry:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._parsers = {}
            cls._instance._register_defaults()
        return cls._instance

    def _register_defaults(self) -> None:
        self.register(PythonParser())
        self.register(JavaScriptParser())
        self.register(TypeScriptParser())
        self.register(GoParser())
        self.register(RustParser())

    def register(self, parser: BaseLanguageParser) -> None:
        for ext in parser.supported_extensions:
            self._parsers[ext.lower()] = parser

    def get_parser(self, file_path: str) -> BaseLanguageParser | None:
        ext = Path(file_path).suffix.lower()
        return self._parsers.get(ext)

    def supports(self, file_path: str) -> bool:
        return self.get_parser(file_path) is not None

    @property
    def supported_languages(self) -> list[str]:
        seen: set[str] = set()
        langs: list[str] = []
        for parser in self._parsers.values():
            if parser.language_name not in seen:
                seen.add(parser.language_name)
                langs.append(parser.language_name)
        return langs

    @property
    def supported_extensions(self) -> list[str]:
        return list(self._parsers.keys())
