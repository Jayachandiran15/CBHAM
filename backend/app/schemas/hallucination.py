from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class EvidencePassageOut(BaseModel):
    point_id: str
    doc_id: str
    title: str
    url: str
    domain: str
    reliability_tier: str
    passage_text: str
    retrieval_score: float
    rerank_score: float


class VerificationOut(BaseModel):
    verdict: str
    entailment_score: float
    contradiction_score: float
    neutral_score: float
    confidence: float
    explanation: str
    nli_model_name: str
    details: Dict[str, Any] = Field(default_factory=dict)


class VerifiedClaimOut(BaseModel):
    claim_index: int
    claim_text: str
    claim_type: str
    is_opinion_or_prediction: bool
    entities: List[str]
    dates: List[str]
    numerical_values: List[Dict[str, Any]]
    evidence: List[EvidencePassageOut]
    verification: VerificationOut


class HallucinationAnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=30000)
    top_k: int = Field(3, ge=1, le=10)


class HallucinationAnalyzeResponse(BaseModel):
    total_claims: int
    supported_count: int
    contradicted_count: int
    insufficient_count: int
    unverifiable_count: int
    claims: List[VerifiedClaimOut]


class VerifyClaimRequest(BaseModel):
    claim_text: str = Field(..., min_length=3, max_length=2000)
    top_k: int = Field(3, ge=1, le=10)


class EvidenceIndexItem(BaseModel):
    point_id: str
    doc_id: str
    title: str
    url: str
    domain: str
    reliability_tier: str
    passage_text: str
