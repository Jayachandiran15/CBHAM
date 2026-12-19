import time
from typing import Any, Dict, Optional

from openai import APIConnectionError, APITimeoutError, OpenAI, RateLimitError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.logging import get_logger
from app.llm.base import (
    BaseLLMAdapter,
    LLMRequest,
    LLMResult,
    ProviderConfigError,
    ProviderExecutionError,
)

logger = get_logger("cbham.llm.openai")


class OpenAIAdapter(BaseLLMAdapter):
    provider_name = "openai"

    def __init__(self, api_key: Optional[str] = None, default_model: str = "gpt-4o-mini"):
        self._api_key = (api_key if api_key is not None else settings.OPENAI_API_KEY).strip()
        self.default_model = default_model

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def _client(self) -> OpenAI:
        if not self.is_configured():
            raise ProviderConfigError("OPENAI_API_KEY is not configured.")
        return OpenAI(api_key=self._api_key, timeout=45.0)

    @retry(
        retry=retry_if_exception_type((APITimeoutError, APIConnectionError, RateLimitError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        reraise=True,
    )
    def _call_api(self, client: OpenAI, request: LLMRequest):
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})
        return client.chat.completions.create(
            model=request.model_name or self.default_model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )

    def generate(self, request: LLMRequest) -> LLMResult:
        client = self._client()
        started = time.perf_counter()
        try:
            completion = self._call_api(client, request)
        except Exception as exc:
            logger.error("OpenAI generation failed", extra={"error": str(exc)})
            raise ProviderExecutionError(f"OpenAI request failed: {exc}") from exc

        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        text = completion.choices[0].message.content or ""
        usage = completion.usage
        in_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        out_tokens = int(getattr(usage, "completion_tokens", 0) or 0)

        return LLMResult(
            provider=self.provider_name,
            model_name=request.model_name or self.default_model,
            text=text.strip(),
            latency_ms=latency_ms,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            estimated_cost_usd=self.estimate_cost(in_tokens, out_tokens, 0.00015, 0.0006),
            is_sandbox=False,
            raw_metadata={"finish_reason": completion.choices[0].finish_reason},
        )

    def test_connection(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        if not self.is_configured():
            return {
                "provider": self.provider_name,
                "configured": False,
                "reachable": False,
                "detail": "OPENAI_API_KEY is not set in backend environment.",
            }
        try:
            res = self.generate(
                LLMRequest(
                    prompt="Reply with the single word OK.",
                    model_name=model_name or self.default_model,
                    temperature=0.0,
                    max_tokens=8,
                )
            )
            return {
                "provider": self.provider_name,
                "configured": True,
                "reachable": True,
                "latency_ms": res.latency_ms,
                "model_name": res.model_name,
                "detail": "Connection verified.",
            }
        except Exception as exc:
            return {
                "provider": self.provider_name,
                "configured": True,
                "reachable": False,
                "detail": str(exc),
            }
