from __future__ import annotations

from functools import lru_cache

from src.core.config import get_settings

from .base_provider import BaseLLMProvider
from .ollama_provider import OllamaProvider


def create_llm_provider(model_override: str | None = None) -> BaseLLMProvider:
    settings = get_settings()
    provider_name = settings.llm.provider

    if provider_name == "ollama":
        return OllamaProvider(model_override=model_override)

    if provider_name == "openai":
        from .openai_provider import OpenAIProvider
        return OpenAIProvider(model_override=model_override)

    raise ValueError(f"Unknown LLM provider: {provider_name}")


@lru_cache(maxsize=1)
def get_default_llm() -> BaseLLMProvider:
    return create_llm_provider()
