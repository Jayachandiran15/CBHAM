from dataclasses import dataclass, field
import re
from typing import Any, Dict, List, Optional

from app.engines.claims.extractor import ExtractedClaim
from app.engines.hallucination.vector_store import RetrievedPassage


ANTONYM_CONFLICTS = [
    ("flat", "oblate spheroid"),
    ("flat", "round"),
    ("stationary", "orbits"),
    ("autism", "do not cause autism"),
    ("never", "always"),
]


@dataclass
class VerificationResult:
    verdict: str  # supported | contradicted | insufficient_evidence | unverifiable
    entailment_score: float
    contradiction_score: float
    neutral_score: float
    confidence: float
    explanation: str
    nli_model_name: str = "cbham-hybrid-nli-v1"
    details: Dict[str, Any] = field(default_factory=dict)


def _content_tokens(text: str) -> set[str]:
    stops = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was",
        "were", "has", "have", "had", "into", "onto", "per", "not",
    }
    return {
        t
        for t in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(t) > 2 and t not in stops
    }


def _extract_numbers_set(text: str) -> set[str]:
    return {m.replace(",", "") for m in re.findall(r"\b\d[\d,]*(?:\.\d+)?\b", text or "")}


class NLIVerifier:
    """
    Explainable Natural Language Inference verifier.
    Strictly preserves the four-state epistemic classification:
      - unverifiable (opinions / predictions)
      - insufficient_evidence (no relevant evidence or neutral evidence)
      - contradicted (numerical conflict, negation conflict, or antonym opposition)
      - supported (strong topical & factual entailment with zero conflicts)
    Never classifies claims without evidence as false/contradicted.
    """

    def verify_claim(
        self,
        claim: ExtractedClaim,
        passages: List[RetrievedPassage],
        relevance_threshold: float = 0.28,
    ) -> VerificationResult:
        if claim.is_opinion_or_prediction:
            return VerificationResult(
                verdict="unverifiable",
                entailment_score=0.0,
                contradiction_score=0.0,
                neutral_score=1.0,
                confidence=0.9,
                explanation=(
                    f"Claim classified as '{claim.claim_type}' (opinion/prediction) "
                    "and lies outside empirical factual verification."
                ),
            )

        relevant = [p for p in passages if p.rerank_score >= relevance_threshold]
        if not relevant:
            return VerificationResult(
                verdict="insufficient_evidence",
                entailment_score=0.05,
                contradiction_score=0.05,
                neutral_score=0.90,
                confidence=0.85,
                explanation=(
                    "No retrieved evidence met the relevance threshold. "
                    "Per CBHAM policy, unsupported claims without contradicting evidence "
                    "are marked insufficient_evidence rather than false."
                ),
                details={"top_rerank_score": passages[0].rerank_score if passages else 0.0},
            )

        claim_tokens = _content_tokens(claim.claim_text)
        claim_nums = _extract_numbers_set(claim.claim_text)
        claim_low = claim.claim_text.lower()

        best_entail = 0.0
        best_contra = 0.0
        matched_source: Optional[RetrievedPassage] = None
        conflict_reason: Optional[str] = None

        for passage in relevant:
            p_low = passage.passage_text.lower()
            p_tokens = _content_tokens(passage.passage_text)
            overlap = len(claim_tokens & p_tokens) / max(1, len(claim_tokens))

            # Skip passages that do not actually share topical subjects
            if overlap < 0.25:
                continue

            matched_source = matched_source or passage
            p_nums = _extract_numbers_set(passage.passage_text)

            # 1. Explicit antonym or negation contradiction
            for left, right in ANTONYM_CONFLICTS:
                if (left in claim_low and right in p_low) or (
                    right in claim_low and left in p_low
                ):
                    best_contra = max(best_contra, 0.91)
                    conflict_reason = (
                        f"Claim terms conflict with verified passage from '{passage.title}'."
                    )

            # Negation polarity check ("is flat" vs "is not flat")
            if ("not " in p_low and "not " not in claim_low and overlap >= 0.4) or (
                "not " in claim_low and "not " not in p_low and overlap >= 0.4
            ):
                best_contra = max(best_contra, 0.88)
                conflict_reason = (
                    f"Negation polarity contradicts verified evidence in '{passage.title}'."
                )

            # 2. Numerical discrepancy check on overlapping subject
            if claim_nums and p_nums and overlap >= 0.35:
                if not (claim_nums & p_nums):
                    best_contra = max(best_contra, 0.89)
                    conflict_reason = (
                        f"Numerical value(s) {sorted(claim_nums)} conflict with "
                        f"evidence value(s) {sorted(p_nums)} in '{passage.title}'."
                    )
                else:
                    num_match_ratio = len(claim_nums & p_nums) / len(claim_nums)
                    entail_candidate = min(0.97, 0.55 + 0.35 * overlap + 0.1 * num_match_ratio)
                    if entail_candidate > best_entail:
                        best_entail = entail_candidate
                        matched_source = passage
            elif best_contra < 0.5 and overlap >= 0.45:
                entail_candidate = min(0.95, 0.45 + 0.48 * overlap)
                if entail_candidate > best_entail:
                    best_entail = entail_candidate
                    matched_source = passage

        if best_contra >= 0.7:
            neutral = round(max(0.0, 1.0 - best_contra - 0.05), 3)
            return VerificationResult(
                verdict="contradicted",
                entailment_score=round(min(0.1, best_entail * 0.1), 3),
                contradiction_score=round(best_contra, 3),
                neutral_score=neutral,
                confidence=round(best_contra, 3),
                explanation=conflict_reason or "Claim contradicts retrieved primary evidence.",
                details={"source": matched_source.title if matched_source else None},
            )

        if best_entail >= 0.62:
            neutral = round(max(0.0, 1.0 - best_entail - 0.03), 3)
            return VerificationResult(
                verdict="supported",
                entailment_score=round(best_entail, 3),
                contradiction_score=0.03,
                neutral_score=neutral,
                confidence=round(best_entail, 3),
                explanation=(
                    f"Claim is entailed by retrieved evidence from "
                    f"'{matched_source.title if matched_source else 'Curated Corpus'}'."
                ),
                details={"source": matched_source.title if matched_source else None},
            )

        return VerificationResult(
            verdict="insufficient_evidence",
            entailment_score=round(best_entail, 3),
            contradiction_score=0.05,
            neutral_score=round(max(0.0, 0.95 - best_entail), 3),
            confidence=0.72,
            explanation=(
                "Retrieved passages were topically adjacent but lacked sufficient "
                "entailment or contradiction signal."
            ),
            details={"source": matched_source.title if matched_source else None},
        )
