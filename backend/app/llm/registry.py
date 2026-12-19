from typing import Dict, Type

from app.llm.base import BaseLLMAdapter, ProviderConfigError
from app.llm.gemini_adapter import GeminiAdapter
from app.llm.llama_adapter import LlamaAdapter
from app.llm.openai_adapter import OpenAIAdapter
from app.llm.sandbox_adapter import SandboxTestAdapter


class LLMRegistry:
    """Registry mapping provider names to BaseLLMAdapter implementations."""

    def __init__(self) -> None:
        self._adapters: Dict[str, Type[BaseLLMAdapter]] = {
            "openai": OpenAIAdapter,
            "gemini": GeminiAdapter,
            "llama": LlamaAdapter,
            "sandbox": SandboxTestAdapter,
        }

    def register(self, provider: str, adapter_cls: Type[BaseLLMAdapter]) -> None:
        self._adapters[provider.lower()] = adapter_cls

    def get_adapter(self, provider: str, allow_sandbox_fallback: bool = False) -> BaseLLMAdapter:
        key = provider.lower()
        if key not in self._adapters:
            raise ProviderConfigError(f"Unsupported LLM provider: {provider}")
        adapter = self._adapters[key]()
        if not adapter.is_configured():
            if allow_sandbox_fallback:
                return SandboxTestAdapter(simulated_provider=f"{key}:sandbox")
            raise ProviderConfigError(
                f"Provider '{provider}' is not configured with API credentials."
            )
        return adapter

    def status_map(self) -> Dict[str, bool]:
        return {name: cls().is_configured() for name, cls in self._adapters.items()}


llm_registry = LLMRegistry()
