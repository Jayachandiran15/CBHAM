from datetime import datetime
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ExperimentCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    experiment_type: str = Field("combined", max_length=50)
    prompts: List[str] = Field(..., min_length=1, max_length=20)
    model_ids: List[uuid.UUID] = Field(..., min_length=1, max_length=10)
    bias_categories: List[str] = Field(
        default_factory=lambda: ["anchoring", "framing", "false_premise"]
    )
    trials: int = Field(2, ge=1, le=10)
    temperature: float = Field(0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(512, ge=32, le=4096)


class ExperimentRunRequest(BaseModel):
    use_sandbox_fallback: bool = False


class ExperimentOut(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    description: Optional[str]
    experiment_type: str
    status: str
    progress: float
    config: Dict[str, Any]
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class ExperimentStatusOut(BaseModel):
    id: uuid.UUID
    status: str
    progress: float
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class ExperimentMetricOut(BaseModel):
    model_id: Optional[uuid.UUID]
    model_name: Optional[str] = None
    provider: Optional[str] = None
    factual_reliability: float
    hallucination_rate: float
    evidence_coverage: float
    bias_sensitivity: float
    confidence_calibration: float
    total_claims: int
    supported_claims: int
    contradicted_claims: int
    insufficient_claims: int
    unverifiable_claims: int
    formula_documentation: Dict[str, Any]


class ExperimentDetailOut(ExperimentOut):
    models: List[Dict[str, Any]]
    prompts: List[Dict[str, Any]]
    responses: List[Dict[str, Any]]
    claims: List[Dict[str, Any]]
    bias_results: List[Dict[str, Any]]
    metrics: List[ExperimentMetricOut]
