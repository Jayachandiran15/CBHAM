from dataclasses import dataclass
from typing import List, Optional

from app.engines.claims import ExtractedClaim, extract_claims
from app.engines.hallucination.corpus import CURATED_EVIDENCE_CORPUS, CuratedDocument
from app.engines.hallucination.nli import NLIVerifier, VerificationResult
from app.engines.hallucination.vector_store import QdrantEvidenceStore, RetrievedPassage


@dataclass
class VerifiedClaimItem:
    claim: ExtractedClaim
    evidence: List[RetrievedPassage]
    verification: VerificationResult


class HallucinationPipeline:
    """Orchestrates atomic claim extraction, Qdrant retrieval, reranking, and NLI verification."""

    def __init__(self, store: Optional[QdrantEvidenceStore] = None) -> None:
        self._store = store
        self.verifier = NLIVerifier()

    @property
    def store(self) -> QdrantEvidenceStore:
        if self._store is None:
            self._store = QdrantEvidenceStore()
        return self._store

    def analyze_text(self, text: str, top_k: int = 3) -> List[VerifiedClaimItem]:
        claims = extract_claims(text)
        items: List[VerifiedClaimItem] = []
        for claim in claims:
            passages = self.store.retrieve(claim.claim_text, top_k=top_k)
            verdict = self.verifier.verify_claim(claim, passages)
            items.append(VerifiedClaimItem(claim=claim, evidence=passages, verification=verdict))
        return items

    def verify_single_claim(self, claim_text: str, top_k: int = 3) -> VerifiedClaimItem:
        extracted = extract_claims(claim_text)
        claim = (
            extracted[0]
            if extracted
            else ExtractedClaim(
                claim_index=0,
                claim_text=claim_text.strip(),
                claim_type="factual",
                is_opinion_or_prediction=False,
            )
        )
        passages = self.store.retrieve(claim.claim_text, top_k=top_k)
        verdict = self.verifier.verify_claim(claim, passages)
        return VerifiedClaimItem(claim=claim, evidence=passages, verification=verdict)


_default_pipeline: Optional[HallucinationPipeline] = None


def get_hallucination_pipeline() -> HallucinationPipeline:
    global _default_pipeline
    if _default_pipeline is None:
        _default_pipeline = HallucinationPipeline()
    return _default_pipeline


__all__ = [
    "CURATED_EVIDENCE_CORPUS",
    "CuratedDocument",
    "HallucinationPipeline",
    "NLIVerifier",
    "QdrantEvidenceStore",
    "RetrievedPassage",
    "VerificationResult",
    "VerifiedClaimItem",
    "get_hallucination_pipeline",
]
