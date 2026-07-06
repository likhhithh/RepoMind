"""Unit tests for code parsers."""
from __future__ import annotations

import pytest

from src.parser.extractors.language_registry import LanguageRegistry
from src.parser.languages.python_parser import PythonParser
from src.parser.languages.typescript_parser import TypeScriptParser
from src.parser.models.code_entity import EntityType


PYTHON_SAMPLE = '''
"""Module docstring."""
import os
from pathlib import Path
from typing import Optional


class UserService:
    """Manages user operations."""

    def __init__(self, db: "Database") -> None:
        self.db = db

    async def get_user(self, user_id: int) -> Optional[dict]:
        """Fetch a user by ID."""
        return await self.db.query(f"SELECT * FROM users WHERE id = {user_id}")

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password."""
        return hashlib.sha256(password.encode()).hexdigest()


def calculate_fibonacci(n: int) -> int:
    """Calculate nth Fibonacci number."""
    if n <= 1:
        return n
    return calculate_fibonacci(n - 1) + calculate_fibonacci(n - 2)
'''

TYPESCRIPT_SAMPLE = '''
import { Injectable } from "@angular/core";
import { HttpClient } from "@angular/common/http";

interface User {
  id: number;
  name: string;
  email: string;
}

@Injectable({ providedIn: "root" })
export class UserService {
  constructor(private http: HttpClient) {}

  async getUser(id: number): Promise<User> {
    return this.http.get<User>(`/api/users/${id}`).toPromise();
  }

  private validateEmail(email: string): boolean {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  }
}

export function formatDate(date: Date): string {
  return date.toISOString().split("T")[0];
}
'''


class TestPythonParser:
    def setup_method(self) -> None:
        self.parser = PythonParser()

    def test_parses_class(self) -> None:
        result = self.parser.parse("test.py", PYTHON_SAMPLE)
        classes = result.classes
        assert len(classes) == 1
        assert classes[0].name == "UserService"
        assert classes[0].entity_type == EntityType.CLASS

    def test_parses_methods(self) -> None:
        result = self.parser.parse("test.py", PYTHON_SAMPLE)
        methods = result.methods
        assert any(m.name == "get_user" for m in methods)
        assert any(m.name == "hash_password" for m in methods)

    def test_parses_functions(self) -> None:
        result = self.parser.parse("test.py", PYTHON_SAMPLE)
        functions = result.functions
        assert any(f.name == "calculate_fibonacci" for f in functions)

    def test_parses_imports(self) -> None:
        result = self.parser.parse("test.py", PYTHON_SAMPLE)
        assert len(result.imports) > 0
        modules = [i.module for i in result.imports]
        assert "pathlib" in modules or any("Path" in str(i.names) for i in result.imports)

    def test_extracts_async(self) -> None:
        result = self.parser.parse("test.py", PYTHON_SAMPLE)
        async_methods = [e for e in result.entities if e.is_async]
        assert any(m.name == "get_user" for m in async_methods)

    def test_extracts_docstring(self) -> None:
        result = self.parser.parse("test.py", PYTHON_SAMPLE)
        classes = result.classes
        assert classes[0].docstring == "Manages user operations."

    def test_file_path_preserved(self) -> None:
        result = self.parser.parse("/some/path/test.py", PYTHON_SAMPLE)
        assert result.file_path == "/some/path/test.py"

    def test_language_is_python(self) -> None:
        result = self.parser.parse("test.py", PYTHON_SAMPLE)
        assert result.language == "python"

    def test_empty_file(self) -> None:
        result = self.parser.parse("empty.py", "")
        assert result.entities == []
        assert result.imports == []


class TestTypeScriptParser:
    def setup_method(self) -> None:
        self.parser = TypeScriptParser()

    def test_parses_interface(self) -> None:
        result = self.parser.parse("test.ts", TYPESCRIPT_SAMPLE)
        interfaces = [e for e in result.entities if e.entity_type == EntityType.INTERFACE]
        assert any(i.name == "User" for i in interfaces)

    def test_parses_class(self) -> None:
        result = self.parser.parse("test.ts", TYPESCRIPT_SAMPLE)
        classes = result.classes
        assert any(c.name == "UserService" for c in classes)

    def test_parses_function(self) -> None:
        result = self.parser.parse("test.ts", TYPESCRIPT_SAMPLE)
        functions = result.functions
        assert any(f.name == "formatDate" for f in functions)

    def test_parses_imports(self) -> None:
        result = self.parser.parse("test.ts", TYPESCRIPT_SAMPLE)
        assert len(result.imports) > 0


class TestLanguageRegistry:
    def test_python_extension(self) -> None:
        registry = LanguageRegistry()
        assert registry.supports("main.py")

    def test_typescript_extension(self) -> None:
        registry = LanguageRegistry()
        assert registry.supports("app.ts")
        assert registry.supports("component.tsx")

    def test_javascript_extension(self) -> None:
        registry = LanguageRegistry()
        assert registry.supports("index.js")

    def test_go_extension(self) -> None:
        registry = LanguageRegistry()
        assert registry.supports("main.go")

    def test_rust_extension(self) -> None:
        registry = LanguageRegistry()
        assert registry.supports("lib.rs")

    def test_unsupported_extension(self) -> None:
        registry = LanguageRegistry()
        assert not registry.supports("binary.exe")
        assert not registry.supports("image.png")

    def test_get_parser_returns_correct_type(self) -> None:
        registry = LanguageRegistry()
        parser = registry.get_parser("test.py")
        assert isinstance(parser, PythonParser)
