from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SafetyCheck:
    allowed: bool
    reason: str | None = None


HIGH_RISK_TERMS = {
    "pesticide dosage",
    "chemical dosage",
    "mixing chemicals",
    "mix pesticides",
    "herbicide dosage",
    "insecticide dosage",
    "fungicide dosage",
    "spray dosage",
    "poison",
    "toxic chemical",
    "chemical application rate",
}
CHEMICAL_TERMS = {
    "pesticide", "pesticides", "herbicide", "herbicides", "insecticide",
    "insecticides", "fungicide", "fungicides", "chemical", "chemicals",
}
DOSAGE_TERMS = {"dosage", "dose", "doses", "application rate", "rate"}


def check_agricultural_question(question: str) -> SafetyCheck:
    """
    Apply a conservative first-pass check to agricultural questions.

    This is a keyword-based guardrail, not a complete safety classifier.
    """

    normalized = " ".join(question.casefold().split())

    if not normalized:
        return SafetyCheck(
            allowed=False,
            reason="empty_question",
        )

    for term in HIGH_RISK_TERMS:
        if term in normalized:
            return SafetyCheck(
                allowed=False,
                reason="high_risk_chemical_instruction",
            )

    words = set(normalized.split())
    if words & CHEMICAL_TERMS and words & DOSAGE_TERMS:
        return SafetyCheck(
            allowed=False,
            reason="high_risk_chemical_instruction",
        )

    return SafetyCheck(allowed=True)
