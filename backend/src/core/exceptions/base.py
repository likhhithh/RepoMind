from __future__ import annotations

from http import HTTPStatus
from typing import Any


class RepoMindError(Exception):
    """Base exception for all RepoMind errors."""

    status_code: int = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code: str = "INTERNAL_ERROR"
    message: str = "An unexpected error occurred."

    def __init__(
        self,
        message: str | None = None,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message or self.__class__.message
        self.error_code = error_code or self.__class__.error_code
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": self.error_code,
            "message": self.message,
            "details": self.details,
        }


class NotFoundError(RepoMindError):
    status_code = HTTPStatus.NOT_FOUND
    error_code = "NOT_FOUND"
    message = "Resource not found."


class ValidationError(RepoMindError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    error_code = "VALIDATION_ERROR"
    message = "Validation failed."


class AuthenticationError(RepoMindError):
    status_code = HTTPStatus.UNAUTHORIZED
    error_code = "AUTHENTICATION_ERROR"
    message = "Authentication required."


class AuthorizationError(RepoMindError):
    status_code = HTTPStatus.FORBIDDEN
    error_code = "AUTHORIZATION_ERROR"
    message = "Insufficient permissions."


class ConflictError(RepoMindError):
    status_code = HTTPStatus.CONFLICT
    error_code = "CONFLICT"
    message = "Resource already exists."


class InternalError(RepoMindError):
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "INTERNAL_ERROR"
    message = "Internal server error."


class ServiceUnavailableError(RepoMindError):
    status_code = HTTPStatus.SERVICE_UNAVAILABLE
    error_code = "SERVICE_UNAVAILABLE"
    message = "Service is temporarily unavailable."


class IngestionError(RepoMindError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    error_code = "INGESTION_ERROR"
    message = "Repository ingestion failed."


class ParseError(RepoMindError):
    status_code = HTTPStatus.UNPROCESSABLE_ENTITY
    error_code = "PARSE_ERROR"
    message = "Code parsing failed."


class EmbeddingError(RepoMindError):
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "EMBEDDING_ERROR"
    message = "Embedding generation failed."


class RetrievalError(RepoMindError):
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "RETRIEVAL_ERROR"
    message = "Retrieval operation failed."


class GraphError(RepoMindError):
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "GRAPH_ERROR"
    message = "Knowledge graph operation failed."


class LLMError(RepoMindError):
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "LLM_ERROR"
    message = "LLM inference failed."


class AgentError(RepoMindError):
    status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    error_code = "AGENT_ERROR"
    message = "Agent execution failed."
