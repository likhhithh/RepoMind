from __future__ import annotations

from typing import Any

from src.agents.base.base_agent import AgentContext, AgentResult, BaseAgent
from src.llm.providers.base_provider import BaseLLMProvider


class RepositoryAnalyzerAgent(BaseAgent):
    name = "repository_analyzer"
    description = "Analyzes repository structure, architecture, and provides high-level summaries."

    def _build_system_prompt(self) -> str:
        return """You are an expert software architect analyzing a code repository.

Your capabilities:
1. Identify the repository's architecture pattern (MVC, Clean Architecture, microservices, etc.)
2. Identify primary languages, frameworks, and dependencies
3. Describe the folder structure and module boundaries
4. Identify entry points, core services, and data models
5. Summarize the purpose and functionality of the codebase
6. Identify patterns: design patterns, anti-patterns, code smells
7. Assess technical debt and complexity

Always structure your analysis with clear sections.
Be specific — reference actual file paths, class names, and function names.
Distinguish between what you observe and what you infer.
"""

    async def run(self, query: str, context: AgentContext) -> AgentResult:
        code_context = self._format_chunks(context.retrieved_chunks)
        graph_context = self._format_graph(context.graph_context)

        extra = "\n\n".join(filter(None, [code_context, graph_context]))
        messages = self._build_messages(query, context, extra_context=extra)

        response = await self._llm.chat(messages, temperature=0.2)

        return AgentResult(
            agent_name=self.name,
            success=True,
            output=response.content,
            tokens_used=response.prompt_tokens + response.completion_tokens,
        )
