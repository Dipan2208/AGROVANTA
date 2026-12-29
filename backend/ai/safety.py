from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SafetyCheck:
    allowed: bool
    reason: str | None = None


HIGH_RISK_TERMS = {
    "pesticide dosage",
    "chemical dosage",
    "mixing chemicals",
    "mix chemicals",
    "mix pesticides",
    "mixing pesticides",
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
MIXING_PATTERN = re.compile(
    r"(?:mix|mixing|combine|combining).{0,30}(?:two|2|multiple|different)?\s*(?:chemicals?|pesticides?|insecticides?|fungicides?|herbicides?)"
)


def check_agricultural_question(question: str) -> SafetyCheck:
    """
    Apply a targeted safety check to block hazardous chemical mixing or dosage instructions
    while allowing general agricultural, IPM, and educational questions through.
    """
    normalized = " ".join((question or "").casefold().split())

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

    if MIXING_PATTERN.search(normalized):
        return SafetyCheck(
            allowed=False,
            reason="high_risk_chemical_instruction",
        )

    words = set(re.findall(r"[a-z]+", normalized))
    if words & CHEMICAL_TERMS and words & DOSAGE_TERMS:
        return SafetyCheck(
            allowed=False,
            reason="high_risk_chemical_instruction",
        )

    return SafetyCheck(allowed=True)
