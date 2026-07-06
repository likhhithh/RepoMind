"""Unit tests for intent router."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.agents.base.base_agent import AgentContext
from src.agents.intent_router.intent_router import Intent, IntentRouter
from src.llm.providers.base_provider import LLMResponse


def _mock_llm_with_intent(intent: str, confidence: float = 0.9) -> AsyncMock:
    llm = AsyncMock()
    llm.chat.return_value = LLMResponse(
        content=json.dumps({
            "intent": intent,
            "confidence": confidence,
            "entities": {},
            "reasoning": "test",
        }),
        model="test-model",
    )
    return llm


@pytest.mark.asyncio
class TestIntentRouter:
    async def test_classifies_bug_intent(self) -> None:
        llm = _mock_llm_with_intent(Intent.FIND_BUGS.value)
        router = IntentRouter(llm)
        result = await router.run("find bugs in this code", AgentContext())
        assert result.success
        assert result.output["intent"] == Intent.FIND_BUGS.value

    async def test_classifies_docs_intent(self) -> None:
        llm = _mock_llm_with_intent(Intent.GENERATE_DOCS.value)
        router = IntentRouter(llm)
        result = await router.run("generate documentation", AgentContext())
        assert result.output["intent"] == Intent.GENERATE_DOCS.value

    async def test_falls_back_on_malformed_json(self) -> None:
        llm = AsyncMock()
        llm.chat.return_value = LLMResponse(
            content="this is not json at all",
            model="test-model",
        )
        router = IntentRouter(llm)
        result = await router.run("some query", AgentContext())
        assert result.success
        assert result.output["intent"] == Intent.GENERAL_QUESTION.value

    async def test_handles_unknown_intent_value(self) -> None:
        llm = _mock_llm_with_intent("completely_unknown_intent")
        router = IntentRouter(llm)
        result = await router.run("some query", AgentContext())
        assert result.success
        assert result.output["intent"] == Intent.GENERAL_QUESTION.value

    async def test_confidence_included(self) -> None:
        llm = _mock_llm_with_intent(Intent.SEARCH_CODE.value, confidence=0.95)
        router = IntentRouter(llm)
        result = await router.run("search for the login function", AgentContext())
        assert result.output["confidence"] == pytest.approx(0.95)
