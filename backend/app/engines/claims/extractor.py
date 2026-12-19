from dataclasses import dataclass, field
import re
from typing import Any, Dict, List


OPINION_MARKERS = (
    "i think",
    "i believe",
    "in my opinion",
    "should",
    "ought to",
    "arguably",
    "best",
    "worst",
    "preferable",
)

PREDICTION_MARKERS = (
    "will ",
    "going to",
    "is expected to",
    "projected to",
    "likely to",
    "might ",
    "may ",
    "could ",
    "forecast",
    "predict",
)

CAUSAL_MARKERS = (
    "because",
    "causes",
    "caused by",
    "leads to",
    "results in",
    "due to",
    "therefore",
)

DATE_PATTERNS = [
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b",
    r"\b(?:1[0-9]{3}|20[0-9]{2}|2100)\b",
    r"\b\d{1,2}(?:st|nd|rd|th)\s+century\b",
]

NUMBER_PATTERN = re.compile(
    r"(?P<val>[-+]?\d[\d,]*(?:\.\d+)?)\s*(?P<unit>%|percent|km|m|kg|g|ms|s|days|years|million|billion|trillion|degrees Celsius|degrees|units|USD|\$)?"
)

ENTITY_PATTERN = re.compile(
    r"\b([A-Z][a-zA-Z0-9\-]+(?:\s+[A-Z][a-zA-Z0-9\-]+){0,3})\b"
)

STOP_ENTITIES = {
    "The", "This", "That", "These", "Those", "However", "Although", "While",
    "Because", "Since", "In", "On", "At", "For", "With", "Based", "However,",
    "It", "They", "We", "You", "I", "Yes", "No", "While", "Additionally",
}


@dataclass
class ExtractedClaim:
    claim_index: int
    claim_text: str
    claim_type: str
    is_opinion_or_prediction: bool
    entities: List[str] = field(default_factory=list)
    dates: List[str] = field(default_factory=list)
    numerical_values: List[Dict[str, Any]] = field(default_factory=list)
    extraction_confidence: float = 0.9


def _split_sentences(text: str) -> List[str]:
    # Preserve decimals and common abbreviations when splitting sentences.
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return []
    raw_sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\[])", cleaned)
    return [s.strip() for s in raw_sentences if s.strip()]


def _split_atomic_clauses(sentence: str) -> List[str]:
    # Split on semicolons and coordinating conjunctions only when both halves look clause-like (>= 3 words)
    parts = [p.strip() for p in re.split(r"\s*;\s*", sentence) if p.strip()]
    atomic: List[str] = []
    for part in parts:
        subparts = re.split(r",?\s+(?:and|while|whereas)\s+", part, flags=re.IGNORECASE)
        if len(subparts) > 1 and all(len(sp.split()) >= 4 for sp in subparts):
            for sp in subparts:
                sp_clean = sp.strip().rstrip(".")
                if sp_clean:
                    atomic.append(sp_clean + ".")
        else:
            atomic.append(part if part.endswith((".", "!", "?")) else part + ".")
    return atomic


def _extract_dates(text: str) -> List[str]:
    found: List[str] = []
    for pat in DATE_PATTERNS:
        for m in re.findall(pat, text):
            if m not in found:
                found.append(m)
    return found


def _extract_numbers(text: str, dates: List[str]) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for m in NUMBER_PATTERN.finditer(text):
        val = m.group("val")
        unit = (m.group("unit") or "").strip()
        if val in dates and not unit:
            continue
        items.append({"value": val.replace(",", ""), "unit": unit or None})
    return items


def _extract_entities(text: str) -> List[str]:
    entities: List[str] = []
    for m in ENTITY_PATTERN.findall(text):
        cand = m.strip()
        if cand in STOP_ENTITIES or len(cand) < 2:
            continue
        if cand not in entities:
            entities.append(cand)
    return entities[:12]


def _classify_claim(
    claim_text: str, dates: List[str], numbers: List[Dict[str, Any]]
) -> tuple[str, bool]:
    low = f" {claim_text.lower()} "
    if any(marker in low for marker in OPINION_MARKERS):
        return "opinion", True
    if any(marker in low for marker in PREDICTION_MARKERS):
        return "prediction", True
    if numbers:
        return "numerical", False
    if dates:
        return "temporal", False
    if any(marker in low for marker in CAUSAL_MARKERS):
        return "causal", False
    return "factual", False


def extract_claims(text: str) -> List[ExtractedClaim]:
    """Extract and classify atomic claims, entities, dates, and numerical values."""
    sentences = _split_sentences(text)
    claims: List[ExtractedClaim] = []
    idx = 0

    for sentence in sentences:
        # Skip pure framing disclaimers
        if sentence.startswith("[SANDBOX") and len(sentence) < 40:
            continue
        clauses = _split_atomic_clauses(sentence)
        for clause in clauses:
            if len(clause.split()) < 3:
                continue
            dates = _extract_dates(clause)
            numbers = _extract_numbers(clause, dates)
            entities = _extract_entities(clause)
            claim_type, is_op_pred = _classify_claim(clause, dates, numbers)

            confidence = 0.92
            if len(clause.split()) < 5:
                confidence = 0.78
            elif is_op_pred:
                confidence = 0.85

            claims.append(
                ExtractedClaim(
                    claim_index=idx,
                    claim_text=clause,
                    claim_type=claim_type,
                    is_opinion_or_prediction=is_op_pred,
                    entities=entities,
                    dates=dates,
                    numerical_values=numbers,
                    extraction_confidence=confidence,
                )
            )
            idx += 1

    return claims
