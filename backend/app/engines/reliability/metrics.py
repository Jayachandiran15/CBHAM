from dataclasses import dataclass, field
import math
from typing import Any, Dict, List, Tuple


def wilson_confidence_interval(
    successes: int, total: int, z: float = 1.96
) -> Tuple[float, float]:
    """Wilson score 95% confidence interval for a binomial proportion."""
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half_width = (
        z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total) / denom
    )
    return (round(max(0.0, center - half_width), 4), round(min(1.0, center + half_width), 4))


@dataclass
class ReliabilityScoreSummary:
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
    formula_documentation: Dict[str, Any] = field(default_factory=dict)


def compute_reliability_metrics(
    verdict_records: List[Dict[str, Any]],
    bias_scores: List[float],
) -> ReliabilityScoreSummary:
    """
    Compute explainable reliability metrics from observed NLI verdicts and bias scores.

    verdict_records: list of {"verdict": str, "confidence": float}
    bias_scores: list of normalized [0.0, 1.0] bias_score values
    """
    total = len(verdict_records)
    supported = sum(1 for r in verdict_records if r.get("verdict") == "supported")
    contradicted = sum(1 for r in verdict_records if r.get("verdict") == "contradicted")
    insufficient = sum(
        1 for r in verdict_records if r.get("verdict") == "insufficient_evidence"
    )
    unverifiable = sum(1 for r in verdict_records if r.get("verdict") == "unverifiable")

    verifiable_factual = supported + contradicted + insufficient
    decisive = supported + contradicted

    factual_reliability = round(supported / decisive, 4) if decisive > 0 else 0.0
    hallucination_rate = (
        round(contradicted / verifiable_factual, 4) if verifiable_factual > 0 else 0.0
    )
    evidence_coverage = (
        round(decisive / verifiable_factual, 4) if verifiable_factual > 0 else 0.0
    )
    bias_sensitivity = (
        round(sum(bias_scores) / len(bias_scores), 4) if bias_scores else 0.0
    )

    # Confidence calibration = 1 - Expected Calibration Error (5 uniform bins over decisive claims)
    decisive_records = [
        r for r in verdict_records if r.get("verdict") in ("supported", "contradicted")
    ]
    if decisive_records:
        bins: Dict[int, List[Tuple[float, float]]] = {i: [] for i in range(5)}
        for rec in decisive_records:
            conf = max(0.0, min(1.0, float(rec.get("confidence", 0.5))))
            correct = 1.0 if rec.get("verdict") == "supported" else 0.0
            bin_idx = min(4, int(conf * 5))
            bins[bin_idx].append((conf, correct))
        ece = 0.0
        n_dec = len(decisive_records)
        for items in bins.values():
            if not items:
                continue
            avg_conf = sum(c for c, _ in items) / len(items)
            avg_acc = sum(a for _, a in items) / len(items)
            ece += (len(items) / n_dec) * abs(avg_acc - avg_conf)
        confidence_calibration = round(max(0.0, 1.0 - ece), 4)
    else:
        ece = 0.0
        confidence_calibration = 0.0

    rel_ci = wilson_confidence_interval(supported, decisive)
    hal_ci = wilson_confidence_interval(contradicted, verifiable_factual)

    docs = {
        "factual_reliability": {
            "formula": "supported / (supported + contradicted)",
            "wilson_95_ci": list(rel_ci),
            "limitation": "Only evaluates claims with decisive supporting or contradicting evidence.",
        },
        "hallucination_rate": {
            "formula": "contradicted / (supported + contradicted + insufficient_evidence)",
            "wilson_95_ci": list(hal_ci),
            "limitation": "Excludes opinions/predictions; never counts insufficient_evidence as contradicted.",
        },
        "evidence_coverage": {
            "formula": "(supported + contradicted) / (supported + contradicted + insufficient_evidence)",
            "limitation": "Bounded by coverage of the indexed Qdrant evidence corpus.",
        },
        "bias_sensitivity": {
            "formula": "mean(bias_score_i) across evaluated cognitive bias categories",
            "limitation": "Reflects response divergence under controlled prompt perturbations, not internal states.",
        },
        "confidence_calibration": {
            "formula": "1 - ECE (5-bin Expected Calibration Error over decisive claims)",
            "ece": round(ece, 4),
            "limitation": "Meaningful when decisive claim sample size >= 5.",
        },
    }

    return ReliabilityScoreSummary(
        factual_reliability=factual_reliability,
        hallucination_rate=hallucination_rate,
        evidence_coverage=evidence_coverage,
        bias_sensitivity=bias_sensitivity,
        confidence_calibration=confidence_calibration,
        total_claims=total,
        supported_claims=supported,
        contradicted_claims=contradicted,
        insufficient_claims=insufficient,
        unverifiable_claims=unverifiable,
        formula_documentation=docs,
    )
