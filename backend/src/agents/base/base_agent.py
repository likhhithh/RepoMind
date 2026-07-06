from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from src.core.logging import get_logger
from src.llm.providers.base_provider import BaseLLMProvider, LLMMessage, LLMTool

logger = get_logger(__name__)


@dataclass
class AgentContext:
    """Shared context passed to every agent in a pipeline."""

    session_id: str = field(default_factory=lambda: str(uuid4()))
    repository_id: str | None = None
    conversation_history: list[LLMMessage] = field(default_factory=list)
    retrieved_chunks: list[dict[str, Any]] = field(default_factory=list)
    graph_context: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    task_memory: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    agent_name: str
    success: bool
    output: str | dict[str, Any]
    tool_calls_made: list[dict[str, Any]] = field(default_factory=list)
    tokens_used: int = 0
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseAgent(ABC):
    """
    Abstract base for all RepoMind agents.

    Each agent has:
    - a system prompt
    - a set of tools
    - access to the LLM provider
    - a run() method returning AgentResult
    """

    name: str = "base_agent"
    description: str = ""

    def __init__(self, llm: BaseLLMProvider) -> None:
        self._llm = llm
        self._tools: list[LLMTool] = []
        self._system_prompt = self._build_system_prompt()
        logger.debug("Agent initialized", agent=self.name)

    @abstractmethod
    def _build_system_prompt(self) -> str:
        """Return the system prompt for this agent."""

    @abstractmethod
    async def run(self, query: str, context: AgentContext) -> AgentResult:
        """Execute the agent and return a structured result."""

    def _build_messages(
        self,
        query: str,
        context: AgentContext,
        extra_context: str = "",
    ) -> list[LLMMessage]:
        messages: list[LLMMessage] = [
            LLMMessage(role="system", content=self._system_prompt),
        ]
        if context.conversation_history:
            messages.extend(context.conversation_history[-6:])

        user_content = query
        if extra_context:
            user_content = f"{extra_context}\n\n---\n\n{query}"
        messages.append(LLMMessage(role="user", content=user_content))
        return messages

    def _format_chunks(self, chunks: list[dict[str, Any]]) -> str:
        if not chunks:
            return ""
        parts: list[str] = ["## Relevant Code Context\n"]
        for i, chunk in enumerate(chunks[:8], 1):
            parts.append(
                f"### [{i}] `{chunk.get('qualified_name', chunk.get('name', 'unknown'))}`"
                f" — {chunk.get('file_path', '')}:{chunk.get('start_line', '')}\n"
                f"```{chunk.get('language', '')}\n{chunk.get('content', '')}\n```\n"
            )
        return "\n".join(parts)

    def _format_graph(self, graph_nodes: list[dict[str, Any]]) -> str:
        if not graph_nodes:
            return ""
        parts = ["## Knowledge Graph Context\n"]
        for node in graph_nodes[:10]:
            parts.append(
                f"- **{node.get('type', 'node')}** `{node.get('name', '')}` "
                f"(file: {node.get('file_path', 'unknown')})"
            )
        return "\n".join(parts)
