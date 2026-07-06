from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any


@dataclass
class LLMMessage:
    role: str  # system | user | assistant
    content: str


@dataclass
class LLMResponse:
    content: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    finish_reason: str = "stop"
    tool_calls: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class LLMTool:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema


class BaseLLMProvider(ABC):
    """Abstract LLM provider interface."""

    @property
    @abstractmethod
    def model(self) -> str:
        """Active model name."""

    @abstractmethod
    async def chat(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Single-shot chat completion."""

    @abstractmethod
    async def stream_chat(
        self,
        messages: list[LLMMessage],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """Streaming chat completion — yields text chunks."""

    async def complete(self, prompt: str, **kwargs: Any) -> str:
        """Convenience wrapper for single-turn prompts."""
        response = await self.chat(
            [LLMMessage(role="user", content=prompt)],
            **kwargs,
        )
        return response.content
