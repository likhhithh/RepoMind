from __future__ import annotations

import json
from typing import Any

from src.agents.base.base_agent import AgentContext, AgentResult, BaseAgent


class CodeReviewAgent(BaseAgent):
    name = "code_review"
    description = "Performs thorough code review with actionable feedback."

    def _build_system_prompt(self) -> str:
        return """You are a senior software engineer conducting a thorough code review.

Review the code for:
1. **Correctness** — Logic errors, off-by-one, null handling
2. **Security** — Injection, auth bypass, secrets exposure, OWASP Top 10
3. **Performance** — N+1 queries, unnecessary computation, memory usage
4. **Maintainability** — Readability, naming, complexity, documentation
5. **Test Coverage** — Missing tests, edge cases not covered
6. **Error Handling** — Proper exception handling, logging
7. **Dependencies** — Unnecessary deps, known vulnerabilities
8. **Best Practices** — Language/framework conventions

Provide structured feedback as JSON:
{
  "verdict": "approve|request_changes|needs_discussion",
  "overall_score": 0-100,
  "comments": [
    {
      "type": "bug|security|performance|style|test|documentation",
      "severity": "critical|high|medium|low|info",
      "file_path": "...",
      "line": <number or null>,
      "title": "...",
      "description": "...",
      "suggestion": "...",
      "code_snippet": "..."
    }
  ],
  "praise": ["things done well"],
  "summary": "overall review summary"
}
"""

    async def run(self, query: str, context: AgentContext) -> AgentResult:
        code_context = self._format_chunks(context.retrieved_chunks)
        extra = code_context or ""
        messages = self._build_messages(query, context, extra_context=extra)
        response = await self._llm.chat(messages, temperature=0.1)

        try:
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            parsed: Any = json.loads(content)
        except (json.JSONDecodeError, IndexError):
            parsed = {
                "verdict": "needs_discussion",
                "overall_score": None,
                "comments": [],
                "praise": [],
                "summary": response.content,
            }

        return AgentResult(
            agent_name=self.name,
            success=True,
            output=parsed,
            tokens_used=response.prompt_tokens + response.completion_tokens,
        )
