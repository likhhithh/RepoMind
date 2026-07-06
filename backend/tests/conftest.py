"""Shared test fixtures and configuration."""
from __future__ import annotations

import os

import pytest

# Point to test env vars before any settings are loaded
os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")
os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("LLM_PROVIDER", "ollama")
os.environ.setdefault("EMBEDDING_PROVIDER", "sentence-transformers")
