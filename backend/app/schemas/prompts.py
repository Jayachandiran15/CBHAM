from typing import Any, Dict, List
from pydantic import BaseModel, Field


class PromptAnalyzeRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=12000)


class PromptAnalyzeResponse(BaseModel):
    raw_text: str
    normalized_text: str
    category: str
    leading_score: float
    leading_signals: List[str]
    assumptions: List[str]
    injection_flags: List[str]
    metadata: Dict[str, Any]


class PromptVariantsRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=12000)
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
    trials: int = Field(1, ge=1, le=20)


class PromptVariantOut(BaseModel):
    condition_type: str
    bias_category: str
    variant_text: str
    trial_index: int
    metadata: Dict[str, Any]


class ClaimExtractRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=30000)


class ExtractedClaimOut(BaseModel):
    claim_index: int
    claim_text: str
    claim_type: str
    is_opinion_or_prediction: bool
    entities: List[str]
    dates: List[str]
    numerical_values: List[Dict[str, Any]]
    extraction_confidence: float
