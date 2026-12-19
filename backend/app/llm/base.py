from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


class ProviderConfigError(RuntimeError):
    """Raised when a required LLM provider credential or endpoint is missing."""


class ProviderExecutionError(RuntimeError):
    """Raised when an LLM provider call fails after retries."""


@dataclass
class LLMRequest:
    prompt: str
    model_name: str
    system_prompt: Optional[str] = None
    temperature: float = 0.2
    max_tokens: int = 1024
    extra_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LLMResult:
    provider: str
    model_name: str
    text: str
    latency_ms: float
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: Optional[float]
    is_sandbox: bool = False
    raw_metadata: Dict[str, Any] = field(default_factory=dict)


class BaseLLMAdapter(ABC):
    """Common provider adapter contract for CBHAM multi-LLM orchestration."""

    provider_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if credentials/endpoint are configured for live calls."""

    @abstractmethod
    def generate(self, request: LLMRequest) -> LLMResult:
        """Execute a synchronous generation request with retry and telemetry."""

    @abstractmethod
    def test_connection(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Verify provider configuration and live reachability."""

    @staticmethod
    def estimate_cost(
        input_tokens: int,
        output_tokens: int,
        cost_in_per_1k: Optional[float],
        cost_out_per_1k: Optional[float],
    ) -> Optional[float]:
        if cost_in_per_1k is None or cost_out_per_1k is None:
            return None
        cost = (input_tokens / 1000.0) * cost_in_per_1k + (
            output_tokens / 1000.0
        ) * cost_out_per_1k
        return round(cost, 8)
