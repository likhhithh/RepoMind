from __future__ import annotations

import json
from enum import Enum
from typing import Any

from src.agents.base.base_agent import AgentContext, AgentResult, BaseAgent
from src.llm.providers.base_provider import BaseLLMProvider, LLMMessage


class Intent(str, Enum):
    EXPLAIN_CODE = "explain_code"
    FIND_BUGS = "find_bugs"
    GENERATE_DOCS = "generate_docs"
    SUGGEST_REFACTORING = "suggest_refactoring"
    GENERATE_TESTS = "generate_tests"
    CODE_REVIEW = "code_review"
    SEARCH_CODE = "search_code"
    ARCHITECTURE_OVERVIEW = "architecture_overview"
    TRACE_EXECUTION = "trace_execution"
    FIND_REFERENCES = "find_references"
    EXPLAIN_ERROR = "explain_error"
    GENERATE_PR_DESCRIPTION = "generate_pr_description"
    GENERAL_QUESTION = "general_question"
    ONBOARDING = "onboarding"


class IntentRouter(BaseAgent):
    name = "intent_router"
    description = "Classifies user queries into structured intents for agent routing."

    def __init__(self, llm: BaseLLMProvider) -> None:
        super().__init__(llm)

    def _build_system_prompt(self) -> str:
        intents = "\n".join(f"- {i.value}" for i in Intent)
        return f"""You are an intent classifier for a code intelligence platform.

Analyze the user's query and determine their primary intent.

Available intents:
{intents}

Respond with ONLY a JSON object in this exact format:
{{
  "intent": "<intent_value>",
  "confidence": <0.0-1.0>,
  "entities": {{
    "file_path": "<if mentioned>",
    "function_name": "<if mentioned>",
    "class_name": "<if mentioned>",
    "language": "<if mentioned>",
    "error_type": "<if mentioned>"
  }},
  "reasoning": "<brief explanation>"
}}
"""

    async def run(self, query: str, context: AgentContext) -> AgentResult:
        messages = [
            LLMMessage(role="system", content=self._system_prompt),
            LLMMessage(role="user", content=f"Classify this query: {query}"),
        ]

        response = await self._llm.chat(messages, temperature=0.0)

        try:
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            parsed = json.loads(content)
            intent_str = parsed.get("intent", Intent.GENERAL_QUESTION.value)

            try:
                intent = Intent(intent_str)
            except ValueError:
                intent = Intent.GENERAL_QUESTION

            return AgentResult(
                agent_name=self.name,
                success=True,
                output={
                    "intent": intent.value,
                    "confidence": parsed.get("confidence", 0.8),
                    "entities": parsed.get("entities", {}),
                    "reasoning": parsed.get("reasoning", ""),
                },
                tokens_used=response.prompt_tokens + response.completion_tokens,
            )

        except (json.JSONDecodeError, KeyError) as exc:
            return AgentResult(
                agent_name=self.name,
                success=True,
                output={
                    "intent": Intent.GENERAL_QUESTION.value,
                    "confidence": 0.5,
                    "entities": {},
                    "reasoning": "Fallback to general question",
                },
                error=str(exc),
            )
