from typing import List
from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_user
from app.engines.hallucination import get_hallucination_pipeline
from app.models.auth import User
from app.schemas.hallucination import (
    EvidenceIndexItem,
    EvidencePassageOut,
    HallucinationAnalyzeRequest,
    HallucinationAnalyzeResponse,
    VerificationOut,
    VerifiedClaimOut,
    VerifyClaimRequest,
)

router = APIRouter(tags=["Hallucination Detection & Evidence"])


def _to_verified_out(item) -> VerifiedClaimOut:
    return VerifiedClaimOut(
        claim_index=item.claim.claim_index,
        claim_text=item.claim.claim_text,
        claim_type=item.claim.claim_type,
        is_opinion_or_prediction=item.claim.is_opinion_or_prediction,
        entities=item.claim.entities,
        dates=item.claim.dates,
        numerical_values=item.claim.numerical_values,
        evidence=[
            EvidencePassageOut(
                point_id=p.point_id,
                doc_id=p.doc_id,
                title=p.title,
                url=p.url,
                domain=p.domain,
                reliability_tier=p.reliability_tier,
                passage_text=p.passage_text,
                retrieval_score=p.retrieval_score,
                rerank_score=p.rerank_score,
            )
            for p in item.evidence
        ],
        verification=VerificationOut(
            verdict=item.verification.verdict,
            entailment_score=item.verification.entailment_score,
            contradiction_score=item.verification.contradiction_score,
            neutral_score=item.verification.neutral_score,
            confidence=item.verification.confidence,
            explanation=item.verification.explanation,
            nli_model_name=item.verification.nli_model_name,
            details=item.verification.details,
        ),
    )


@router.post("/hallucinations/analyze", response_model=HallucinationAnalyzeResponse)
def analyze_hallucinations(
    payload: HallucinationAnalyzeRequest,
    current_user: User = Depends(get_current_user),
):
    pipeline = get_hallucination_pipeline()
    items = pipeline.analyze_text(payload.text, top_k=payload.top_k)
    verdicts = [it.verification.verdict for it in items]
    return HallucinationAnalyzeResponse(
        total_claims=len(items),
        supported_count=sum(1 for v in verdicts if v == "supported"),
        contradicted_count=sum(1 for v in verdicts if v == "contradicted"),
        insufficient_count=sum(1 for v in verdicts if v == "insufficient_evidence"),
        unverifiable_count=sum(1 for v in verdicts if v == "unverifiable"),
        claims=[_to_verified_out(it) for it in items],
    )


@router.post("/hallucinations/verify-claim", response_model=VerifiedClaimOut)
def verify_single_claim(
    payload: VerifyClaimRequest,
    current_user: User = Depends(get_current_user),
):
    pipeline = get_hallucination_pipeline()
    item = pipeline.verify_single_claim(payload.claim_text, top_k=payload.top_k)
    return _to_verified_out(item)


@router.get("/evidence", response_model=List[EvidenceIndexItem])
def list_evidence_corpus(
    q: str = Query("", max_length=300),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
):
    pipeline = get_hallucination_pipeline()
    if q.strip():
        hits = pipeline.store.retrieve(q.strip(), top_k=min(limit, 10))
        return [
            EvidenceIndexItem(
                point_id=h.point_id,
                doc_id=h.doc_id,
                title=h.title,
                url=h.url,
                domain=h.domain,
                reliability_tier=h.reliability_tier,
                passage_text=h.passage_text,
            )
            for h in hits
        ]
    rows = pipeline.store.list_all(limit=limit)
    return [
        EvidenceIndexItem(
            point_id=str(r.get("point_id", "")),
            doc_id=str(r.get("doc_id", "")),
            title=str(r.get("title", "")),
            url=str(r.get("url", "")),
            domain=str(r.get("domain", "")),
            reliability_tier=str(r.get("reliability_tier", "")),
            passage_text=str(r.get("passage_text", "")),
        )
        for r in rows
    ]
