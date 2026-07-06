"""Integration tests for FastAPI endpoints."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from src.main import app


@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
class TestHealthEndpoint:
    async def test_health_returns_ok(self, client: AsyncClient) -> None:
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["data"]["status"] == "ok"
        assert "uptime_seconds" in data["data"]


@pytest.mark.asyncio
class TestRepositoryEndpoints:
    async def test_list_repositories(self, client: AsyncClient) -> None:
        with patch("src.api.v1.endpoints.repositories.get_db_session") as mock_db:
            mock_session = AsyncMock()
            mock_session.execute.return_value.scalars.return_value.all.return_value = []
            mock_db.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_db.return_value.__aexit__ = AsyncMock(return_value=None)

            resp = await client.get("/api/v1/repositories")
            assert resp.status_code == 200


@pytest.mark.asyncio
class TestChatEndpoint:
    async def test_chat_returns_response(self, client: AsyncClient) -> None:
        mock_result = {
            "response": "This is a test response.",
            "intent": "general_question",
            "retrieved_count": 0,
            "sources": [],
            "agent_used": "response_generator",
            "tokens_used": 100,
        }

        with patch(
            "src.agents.orchestrator.agent_orchestrator.AgentOrchestrator.process",
            new_callable=AsyncMock,
            return_value=mock_result,
        ):
            resp = await client.post(
                "/api/v1/chat",
                json={"query": "What does this code do?"},
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["success"] is True
            assert data["data"]["response"] == "This is a test response."

    async def test_chat_search(self, client: AsyncClient) -> None:
        with patch(
            "src.retrieval.hybrid.hybrid_retriever.HybridRetriever.retrieve",
            new_callable=AsyncMock,
            return_value=[],
        ):
            resp = await client.post(
                "/api/v1/chat/search",
                json={"query": "find login function"},
            )
            assert resp.status_code == 200
            data = resp.json()
            assert isinstance(data["data"], list)
