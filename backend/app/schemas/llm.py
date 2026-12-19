import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ModelOut(BaseModel):
    id: uuid.UUID
    provider: str
    model_name: str
    display_name: str
    is_enabled: bool
    configured: bool
    default_params: Dict[str, Any]
    cost_per_1k_input_tokens: Optional[float] = None
    cost_per_1k_output_tokens: Optional[float] = None


class TestConnectionRequest(BaseModel):
    provider: str = Field(..., min_length=2, max_length=50)
    model_name: Optional[str] = None


class TestConnectionResponse(BaseModel):
    provider: str
    configured: bool
    reachable: bool
    latency_ms: Optional[float] = None
    model_name: Optional[str] = None
    detail: str


class LLMGenerateRequest(BaseModel):
    provider: str = Field(..., min_length=2, max_length=50)
    model_name: Optional[str] = None
    prompt: str = Field(..., min_length=1, max_length=12000)
    system_prompt: Optional[str] = Field(None, max_length=4000)
    temperature: float = Field(0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(512, ge=16, le=8192)
    use_sandbox_fallback: bool = False


class LLMGenerateResponse(BaseModel):
    provider: str
    model_name: str
    text: str
    latency_ms: float
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: Optional[float] = None
    is_sandbox: bool = False
    raw_metadata: Dict[str, Any] = Field(default_factory=dict)


class LLMCompareRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=12000)
    system_prompt: Optional[str] = None
    model_ids: List[uuid.UUID] = Field(..., min_length=1, max_length=10)
    temperature: float = Field(0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(512, ge=16, le=4096)
    use_sandbox_fallback: bool = False


class LLMCompareItem(BaseModel):
    model_id: uuid.UUID
    provider: str
    model_name: str
    display_name: str
    status: str
    result: Optional[LLMGenerateResponse] = None
    error: Optional[str] = None


class LLMCompareResponse(BaseModel):
    prompt: str
    results: List[LLMCompareItem]
