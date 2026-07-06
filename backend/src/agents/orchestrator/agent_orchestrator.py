from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

from src.agents.base.base_agent import AgentContext
from src.agents.bug_detection.bug_detection_agent import BugDetectionAgent
from src.agents.code_review.code_review_agent import CodeReviewAgent
from src.agents.documentation.documentation_agent import DocumentationAgent
from src.agents.intent_router.intent_router import Intent, IntentRouter
from src.agents.refactoring.refactoring_agent import RefactoringAgent
from src.agents.repository_analyzer.repository_analyzer import RepositoryAnalyzerAgent
from src.agents.response_generator.response_generator import ResponseGeneratorAgent
from src.agents.test_generation.test_generation_agent import TestGenerationAgent
from src.core.logging import get_logger
from src.llm.providers.provider_factory import create_llm_provider
from src.retrieval.hybrid.hybrid_retriever import HybridRetriever

logger = get_logger(__name__)


class AgentOrchestrator:
    """
    Routes queries through the appropriate agent pipeline based on intent.

    Pipeline:
    1. IntentRouter classifies the query
    2. HybridRetriever fetches relevant context
    3. Specialized agent runs analysis
    4. ResponseGenerator synthesizes the final answer
    """

    def __init__(self, retriever: HybridRetriever) -> None:
        self._retriever = retriever
        llm = create_llm_provider()

        self._router = IntentRouter(llm)
        self._repo_analyzer = RepositoryAnalyzerAgent(llm)
        self._bug_detector = BugDetectionAgent(llm)
        self._doc_agent = DocumentationAgent(llm)
        self._test_agent = TestGenerationAgent(llm)
        self._refactor_agent = RefactoringAgent(llm)
        self._review_agent = CodeReviewAgent(llm)
        self._response_gen = ResponseGeneratorAgent(llm)

        self._intent_to_agent = {
            Intent.FIND_BUGS: self._bug_detector,
            Intent.GENERATE_DOCS: self._doc_agent,
            Intent.GENERATE_TESTS: self._test_agent,
            Intent.SUGGEST_REFACTORING: self._refactor_agent,
            Intent.CODE_REVIEW: self._review_agent,
            Intent.ARCHITECTURE_OVERVIEW: self._repo_analyzer,
        }

    async def process(
        self,
        query: str,
        repository_id: str | None = None,
        conversation_history: list[dict[str, Any]] | None = None,
        stream: bool = False,
    ) -> dict[str, Any] | AsyncIterator[str]:
        context = AgentContext(
            repository_id=repository_id,
        )

        if conversation_history:
            from src.llm.providers.base_provider import LLMMessage
            context.conversation_history = [
                LLMMessage(role=m["role"], content=m["content"])
                for m in conversation_history[-10:]
            ]

        # Step 1: Classify intent
        router_result = await self._router.run(query, context)
        intent_data = router_result.output
        intent = Intent(intent_data.get("intent", Intent.GENERAL_QUESTION.value))
        logger.info("Intent classified", intent=intent.value, confidence=intent_data.get("confidence"))

        # Step 2: Retrieve context
        filter_params: dict[str, Any] = {}
        entities = intent_data.get("entities", {})
        if entities.get("language"):
            filter_params["language"] = entities["language"]

        retrieval_results = await self._retriever.retrieve(
            query=query,
            repository_id=repository_id,
            filters=filter_params if filter_params else None,
        )
        context.retrieved_chunks = [
            {
                "chunk_id": r.chunk_id,
                "file_path": r.file_path,
                "content": r.content,
                "name": r.name,
                "qualified_name": r.qualified_name,
                "language": r.language,
                "chunk_type": r.chunk_type,
                "start_line": r.start_line,
                "end_line": r.end_line,
                "score": r.score,
                **r.metadata,
            }
            for r in retrieval_results
        ]

        # Step 3: Run specialized agent if applicable
        specialist = self._intent_to_agent.get(intent)
        if specialist:
            specialist_result = await specialist.run(query, context)
            context.task_memory["agent_outputs"] = {
                specialist.name: specialist_result.output
            }
            logger.info(
                "Specialist agent complete",
                agent=specialist.name,
                tokens=specialist_result.tokens_used,
            )

        # Step 4: Generate final response
        if stream:
            return self._response_gen.stream(query, context)

        final_result = await self._response_gen.run(query, context)

        return {
            "response": final_result.output,
            "intent": intent.value,
            "retrieved_count": len(context.retrieved_chunks),
            "sources": [
                {
                    "file": r.file_path,
                    "name": r.name,
                    "line": r.start_line,
                    "score": r.score,
                }
                for r in retrieval_results[:5]
            ],
            "agent_used": specialist.name if specialist else "response_generator",
            "tokens_used": final_result.tokens_used,
        }
