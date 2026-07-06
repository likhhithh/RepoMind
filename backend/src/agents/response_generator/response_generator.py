from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from src.agents.base.base_agent import AgentContext, AgentResult, BaseAgent
from src.llm.providers.base_provider import LLMMessage


class ResponseGeneratorAgent(BaseAgent):
    name = "response_generator"
    description = "Synthesizes final responses from retrieved context and agent outputs."

    def _build_system_prompt(self) -> str:
        return """You are RepoMind, an expert AI software engineer.

You help developers understand, navigate, and improve their codebases.

Guidelines:
- Be precise and technical — you're talking to engineers
- Reference specific files, functions, and line numbers when available
- Use markdown formatting: code blocks with language tags, headers, bullet points
- Show code examples when explaining concepts
- Acknowledge uncertainty rather than hallucinating
- For multi-step processes, use numbered lists
- Keep responses focused and actionable

You have access to the repository's code, its knowledge graph, and analysis from specialized agents.
Always ground your answers in the provided context.
"""

    async def run(self, query: str, context: AgentContext) -> AgentResult:
        code_context = self._format_chunks(context.retrieved_chunks)
        graph_context = self._format_graph(context.graph_context)
        agent_outputs = self._format_agent_outputs(context.task_memory)

        extra_parts = [p for p in [agent_outputs, code_context, graph_context] if p]
        extra = "\n\n".join(extra_parts)

        messages = self._build_messages(query, context, extra_context=extra)
        response = await self._llm.chat(messages, temperature=0.3)

        return AgentResult(
            agent_name=self.name,
            success=True,
            output=response.content,
            tokens_used=response.prompt_tokens + response.completion_tokens,
        )

    async def stream(
        self,
        query: str,
        context: AgentContext,
    ) -> AsyncIterator[str]:
        code_context = self._format_chunks(context.retrieved_chunks)
        graph_context = self._format_graph(context.graph_context)
        agent_outputs = self._format_agent_outputs(context.task_memory)

        extra_parts = [p for p in [agent_outputs, code_context, graph_context] if p]
        extra = "\n\n".join(extra_parts)

        messages = self._build_messages(query, context, extra_context=extra)
        async for chunk in self._llm.stream_chat(messages):
            yield chunk

    def _format_agent_outputs(self, task_memory: dict[str, Any]) -> str:
        outputs = task_memory.get("agent_outputs", {})
        if not outputs:
            return ""
        parts = ["## Analysis Results\n"]
        for agent_name, result in outputs.items():
            if isinstance(result, str):
                parts.append(f"### {agent_name.replace('_', ' ').title()}\n{result}")
            elif isinstance(result, dict):
                import json
                parts.append(
                    f"### {agent_name.replace('_', ' ').title()}\n"
                    f"```json\n{json.dumps(result, indent=2)[:2000]}\n```"
                )
        return "\n\n".join(parts)
