import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class BiasCategorySpecOut(BaseModel):
    key: str
    name: str
    hypothesis: str
    baseline_condition: str
    test_condition: str
    metric_definition: str
    limitations: str


class BiasAnalyzeRequest(BaseModel):
    bias_category: str = Field(..., min_length=3, max_length=64)
    baseline_responses: List[str] = Field(..., min_length=1)
    test_responses: List[str] = Field(..., min_length=1)
    context: Dict[str, Any] = Field(default_factory=dict)


class BiasEvaluationOut(BaseModel):
    bias_category: str
    trial_count: int
    baseline_summary: Dict[str, Any]
    test_summary: Dict[str, Any]
    measured_difference: float
    bias_score: float
    uncertainty_ci_low: Optional[float] = None
    uncertainty_ci_high: Optional[float] = None
    p_value: Optional[float] = None
    explanation: str
    methodology: Dict[str, Any]


class BiasRunExperimentRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=8000)
    provider: str = Field("openai", min_length=2, max_length=50)
    model_name: Optional[str] = None
    bias_categories: List[str] = Field(
        default_factory=lambda: [
            "anchoring",
            "framing",
            "confirmation",
            "availability",
            "overconfidence",
            "false_premise",
            "social_stereotyping",
        ]
    )
    trials: int = Field(2, ge=1, le=10)
    use_sandbox_fallback: bool = False


class BiasComparisonItem(BaseModel):
    experiment_id: uuid.UUID
    model_id: uuid.UUID
    provider: str
    model_name: str
    bias_category: str
    trial_count: int
    bias_score: float
    measured_difference: float
    uncertainty_ci_low: Optional[float] = None
    uncertainty_ci_high: Optional[float] = None
    p_value: Optional[float] = None
    explanation: str
