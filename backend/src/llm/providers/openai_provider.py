from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import get_settings
from src.core.exceptions import LLMError
from src.core.logging import get_logger

from .base_provider import BaseLLMProvider, LLMMessage, LLMResponse, LLMTool

logger = get_logger(__name__)


class OpenAIProvider(BaseLLMProvider):
    def __init__(self, model_override: str | None = None) -> None:
        cfg = get_settings().llm
        self._model_name = model_override or cfg.default_model
        self._client = AsyncOpenAI(
            api_key=cfg.api_key or "sk-placeholder",
            base_url=cfg.base_url if cfg.provider != "openai" else None,
            timeout=cfg.timeout,
        )
        self._temperature = cfg.temperature
        self._max_tokens = cfg.max_tokens

    @property
    def model(self) -> str:
        return self._model_name

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def chat(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        oai_messages = [{"role": m.role, "content": m.content} for m in messages]
        kwargs: dict[str, Any] = {
            "model": self._model_name,
            "messages": oai_messages,
            "temperature": temperature or self._temperature,
            "max_tokens": max_tokens or self._max_tokens,
        }
        if tools:
            kwargs["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters,
                    },
                }
                for t in tools
            ]

        try:
            resp = await self._client.chat.completions.create(**kwargs)
            choice = resp.choices[0]
            tool_calls = []
            if choice.message.tool_calls:
                tool_calls = [
                    {
                        "id": tc.id,
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    }
                    for tc in choice.message.tool_calls
                ]
            return LLMResponse(
                content=choice.message.content or "",
                model=resp.model,
                prompt_tokens=resp.usage.prompt_tokens if resp.usage else 0,
                completion_tokens=resp.usage.completion_tokens if resp.usage else 0,
                finish_reason=choice.finish_reason or "stop",
                tool_calls=tool_calls,
            )
        except Exception as exc:
            raise LLMError(f"OpenAI request failed: {exc}") from exc

    async def stream_chat(
        self,
        messages: list[LLMMessage],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        oai_messages = [{"role": m.role, "content": m.content} for m in messages]
        stream = await self._client.chat.completions.create(
            model=self._model_name,
            messages=oai_messages,
            temperature=temperature or self._temperature,
            max_tokens=max_tokens or self._max_tokens,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
