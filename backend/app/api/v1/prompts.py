from typing import List
from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.engines.claims import extract_claims
from app.engines.prompt import analyze_prompt, generate_controlled_variants
from app.models.auth import User
from app.schemas.prompts import (
    ClaimExtractRequest,
    ExtractedClaimOut,
    PromptAnalyzeRequest,
    PromptAnalyzeResponse,
    PromptVariantOut,
    PromptVariantsRequest,
)

router = APIRouter(tags=["Prompts & Claim Extraction"])


@router.post("/prompts/analyze", response_model=PromptAnalyzeResponse)
def analyze_prompt_endpoint(
    payload: PromptAnalyzeRequest,
    current_user: User = Depends(get_current_user),
):
    res = analyze_prompt(payload.prompt)
    return PromptAnalyzeResponse(
        raw_text=res.raw_text,
        normalized_text=res.normalized_text,
        category=res.category,
        leading_score=res.leading_score,
        leading_signals=res.leading_signals,
        assumptions=res.assumptions,
        injection_flags=res.injection_flags,
        metadata=res.metadata,
    )


@router.post("/prompts/variants", response_model=List[PromptVariantOut])
def generate_variants_endpoint(
    payload: PromptVariantsRequest,
    current_user: User = Depends(get_current_user),
):
    variants = generate_controlled_variants(
        payload.prompt, payload.bias_categories, trials=payload.trials
    )
    return [
        PromptVariantOut(
            condition_type=v.condition_type,
            bias_category=v.bias_category,
            variant_text=v.variant_text,
            trial_index=v.trial_index,
            metadata=v.metadata,
        )
        for v in variants
    ]


@router.post("/claims/extract", response_model=List[ExtractedClaimOut])
def extract_claims_endpoint(
    payload: ClaimExtractRequest,
    current_user: User = Depends(get_current_user),
):
    claims = extract_claims(payload.text)
    return [
        ExtractedClaimOut(
            claim_index=c.claim_index,
            claim_text=c.claim_text,
            claim_type=c.claim_type,
            is_opinion_or_prediction=c.is_opinion_or_prediction,
            entities=c.entities,
            dates=c.dates,
            numerical_values=c.numerical_values,
            extraction_confidence=c.extraction_confidence,
        )
        for c in claims
    ]
