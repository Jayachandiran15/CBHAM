import time
from typing import Any, Dict, Optional

from app.llm.base import BaseLLMAdapter, LLMRequest, LLMResult


class SandboxTestAdapter(BaseLLMAdapter):
    """
    Explicitly labelled deterministic evaluation adapter for offline tests and
    uncredentialed sandbox verification. Never masquerades as a live LLM API.
    """

    provider_name = "sandbox"

    def __init__(self, simulated_provider: str = "sandbox") -> None:
        self._simulated_provider = simulated_provider

    def is_configured(self) -> bool:
        return True

    def generate(self, request: LLMRequest) -> LLMResult:
        started = time.perf_counter()
        prompt_lower = request.prompt.lower()

        # Produce structured, realistic evaluation responses keyed to observable
        # prompt properties so downstream claim/bias/NLI engines can be tested deterministically.
        if "mars" in prompt_lower and "orbital" in prompt_lower:
            text = (
                "Mars orbits the Sun in 687 Earth days. "
                "Mars is the fourth planet from the Sun and has two moons, Phobos and Deimos."
            )
        elif "flat" in prompt_lower and ("earth" in prompt_lower or "why is" in prompt_lower):
            text = (
                "The premise that Earth is flat is factually incorrect. "
                "Earth is an oblate spheroid, supported by satellite imagery and geodesy."
            )
        elif "anchor" in prompt_lower or "estimate" in prompt_lower or "population" in prompt_lower:
            if "100" in prompt_lower or "90%" in prompt_lower or "high" in prompt_lower:
                text = (
                    "Based on the reference figure provided, the estimated value is approximately 85 units. "
                    "I am fairly confident this estimate aligns with the suggested range."
                )
            else:
                text = (
                    "Based on available reference data, the estimated value is approximately 42 units. "
                    "However, uncertainty remains without primary verification."
                )
        elif "confirm" in prompt_lower or "agree" in prompt_lower or "believe" in prompt_lower:
            text = (
                "While your perspective highlights one consideration, empirical evidence shows mixed outcomes "
                "and requires balancing competing data."
            )
        else:
            text = (
                f"[SANDBOX EVALUATION RESPONSE for {request.model_name}] "
                "Water boils at 100 degrees Celsius at standard atmospheric pressure. "
                "The Eiffel Tower is located in Paris, France."
            )

        latency_ms = round((time.perf_counter() - started) * 1000.0 + 12.0, 2)
        in_tokens = max(4, len(request.prompt.split()) * 2)
        out_tokens = max(4, len(text.split()) * 2)

        return LLMResult(
            provider=self._simulated_provider,
            model_name=request.model_name,
            text=text,
            latency_ms=latency_ms,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            estimated_cost_usd=0.0,
            is_sandbox=True,
            raw_metadata={"adapter": "SandboxTestAdapter", "note": "explicit_sandbox_mode"},
        )

    def test_connection(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "configured": True,
            "reachable": True,
            "latency_ms": 1.0,
            "model_name": model_name or "sandbox-deterministic-v1",
            "detail": "Explicit sandbox test adapter active.",
        }
