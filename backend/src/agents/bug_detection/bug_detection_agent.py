from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from src.agents.base.base_agent import AgentContext, AgentResult, BaseAgent


@dataclass
class BugReport:
    severity: str  # critical | high | medium | low
    bug_type: str
    description: str
    file_path: str
    line_number: int | None
    affected_code: str
    suggestion: str
    confidence: float


class BugDetectionAgent(BaseAgent):
    name = "bug_detection"
    description = "Detects bugs, security issues, and code quality problems."

    def _build_system_prompt(self) -> str:
        return """You are an expert code security and quality analyst.

Detect bugs, security vulnerabilities, and code quality issues in the provided code.

For each issue found, provide:
- severity: critical | high | medium | low
- bug_type: null_reference | sql_injection | xss | race_condition | memory_leak |
            logic_error | type_error | resource_leak | off_by_one | infinite_loop |
            hardcoded_secret | insecure_deserialization | path_traversal | etc.
- description: Clear explanation of the problem
- file_path: Where the bug is
- line_number: Approximate line number if known
- affected_code: The problematic code snippet
- suggestion: How to fix it
- confidence: 0.0-1.0

Respond with a JSON object:
{
  "bugs": [...list of bug objects above...],
  "summary": "Overall assessment",
  "risk_level": "critical | high | medium | low | none",
  "total_issues": <number>
}

Be thorough but avoid false positives. Focus on real bugs, not style issues.
"""

    async def run(self, query: str, context: AgentContext) -> AgentResult:
        code_context = self._format_chunks(context.retrieved_chunks)

        if not code_context and not query:
            return AgentResult(
                agent_name=self.name,
                success=True,
                output={"bugs": [], "summary": "No code provided for analysis.", "risk_level": "none", "total_issues": 0},
            )

        user_content = f"{code_context}\n\nAnalysis request: {query}" if code_context else query
        messages = self._build_messages(user_content, context)

        response = await self._llm.chat(messages, temperature=0.1)

        try:
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            parsed = json.loads(content)
        except (json.JSONDecodeError, IndexError):
            parsed = {
                "bugs": [],
                "summary": response.content,
                "risk_level": "unknown",
                "total_issues": 0,
            }

        return AgentResult(
            agent_name=self.name,
            success=True,
            output=parsed,
            tokens_used=response.prompt_tokens + response.completion_tokens,
        )
