from __future__ import annotations

import json
from typing import Any

from src.agents.base.base_agent import AgentContext, AgentResult, BaseAgent


class RefactoringAgent(BaseAgent):
    name = "refactoring"
    description = "Suggests and generates code refactoring improvements."

    def _build_system_prompt(self) -> str:
        return """You are an expert software engineer specializing in code quality and refactoring.

Analyze code and suggest concrete refactoring improvements.

Categories of improvements to consider:
1. **Design Patterns** — Apply appropriate design patterns
2. **SOLID Principles** — Single responsibility, Open/Closed, etc.
3. **DRY** — Eliminate code duplication
4. **Naming** — Improve variable, function, class names
5. **Function Decomposition** — Break large functions into smaller ones
6. **Complexity Reduction** — Reduce cyclomatic complexity
7. **Type Safety** — Add type hints, generics
8. **Error Handling** — Improve exception handling
9. **Performance** — Optimize algorithms and data structures
10. **Readability** — Improve code clarity

For each suggestion:
- Explain WHY it should be refactored
- Show BEFORE and AFTER code
- Note any trade-offs

Format your response as JSON:
{
  "suggestions": [
    {
      "category": "...",
      "priority": "high|medium|low",
      "description": "...",
      "before": "...",
      "after": "...",
      "rationale": "...",
      "file_path": "...",
      "line_range": [start, end]
    }
  ],
  "overall_quality_score": 0-100,
  "summary": "..."
}
"""

    async def run(self, query: str, context: AgentContext) -> AgentResult:
        code_context = self._format_chunks(context.retrieved_chunks)
        extra = code_context or ""
        messages = self._build_messages(query, context, extra_context=extra)
        response = await self._llm.chat(messages, temperature=0.2)

        try:
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            parsed: Any = json.loads(content)
        except (json.JSONDecodeError, IndexError):
            parsed = {"suggestions": [], "overall_quality_score": None, "summary": response.content}

        return AgentResult(
            agent_name=self.name,
            success=True,
            output=parsed,
            tokens_used=response.prompt_tokens + response.completion_tokens,
        )
