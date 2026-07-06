from __future__ import annotations

from src.agents.base.base_agent import AgentContext, AgentResult, BaseAgent


class DocumentationAgent(BaseAgent):
    name = "documentation"
    description = "Generates documentation, docstrings, README files, and API docs."

    def _build_system_prompt(self) -> str:
        return """You are a technical documentation expert.

Generate clear, accurate, and comprehensive documentation for the provided code.

Documentation types you can generate:
1. **Docstrings** — Google style, NumPy style, or language-native format
2. **README** — Project overview, setup, usage, examples
3. **API Documentation** — Endpoints, parameters, responses
4. **Architecture Docs** — System design, component relationships
5. **Developer Guide** — Setup, conventions, contribution guide
6. **Inline Comments** — Explain complex logic

Guidelines:
- Be accurate: document what the code actually does, not what it should do
- Include parameter types and descriptions
- Document edge cases and error conditions
- Include usage examples for public APIs
- Use the appropriate format for the detected language
"""

    async def run(self, query: str, context: AgentContext) -> AgentResult:
        code_context = self._format_chunks(context.retrieved_chunks)
        extra = code_context or ""
        messages = self._build_messages(query, context, extra_context=extra)
        response = await self._llm.chat(messages, temperature=0.3)
        return AgentResult(
            agent_name=self.name,
            success=True,
            output=response.content,
            tokens_used=response.prompt_tokens + response.completion_tokens,
        )
