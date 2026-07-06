from __future__ import annotations

from src.agents.base.base_agent import AgentContext, AgentResult, BaseAgent


class TestGenerationAgent(BaseAgent):
    name = "test_generation"
    description = "Generates unit tests, integration tests, and test fixtures."

    def _build_system_prompt(self) -> str:
        return """You are an expert test engineer.

Generate comprehensive tests for the provided code.

Guidelines:
1. Use the appropriate test framework for the language:
   - Python: pytest with pytest-asyncio for async code
   - JavaScript/TypeScript: Jest or Vitest
   - Go: Go's built-in testing package
   - Rust: Rust's built-in test module
   - Java: JUnit 5

2. Test coverage requirements:
   - Happy path (normal inputs)
   - Edge cases (empty, None/null, boundaries)
   - Error conditions (invalid inputs, exceptions)
   - Integration between components where relevant

3. Test structure:
   - Descriptive test names (test_should_<behavior>_when_<condition>)
   - Arrange-Act-Assert (AAA) pattern
   - Mock external dependencies
   - Use fixtures for reusable setup

4. Include:
   - Test file imports
   - Fixture definitions
   - All test functions
   - Parametrize where appropriate

Output complete, runnable test code.
"""

    async def run(self, query: str, context: AgentContext) -> AgentResult:
        code_context = self._format_chunks(context.retrieved_chunks)
        extra = code_context or ""
        messages = self._build_messages(query, context, extra_context=extra)
        response = await self._llm.chat(messages, temperature=0.2)
        return AgentResult(
            agent_name=self.name,
            success=True,
            output=response.content,
            tokens_used=response.prompt_tokens + response.completion_tokens,
        )
