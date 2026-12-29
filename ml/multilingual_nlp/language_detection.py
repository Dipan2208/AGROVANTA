from __future__ import annotations

import re
from dataclasses import dataclass

SCRIPT_RANGES: dict[str, tuple[int, int]] = {
    "hi": (0x0900, 0x097F),  # Devanagari
    "bn": (0x0980, 0x09FF),  # Bengali
    "pa": (0x0A00, 0x0A7F),  # Gurmukhi
    "ta": (0x0B80, 0x0BFF),  # Tamil
    "te": (0x0C00, 0x0C7F),  # Telugu
}

ROMANIZED_HINTS: dict[str, tuple[str, ...]] = {
    "hi": ("kya", "kaise", "fasal", "kheti", "mitti", "khad", "sinchai", "keet", "rog", "gehu", "dhan"),
    "bn": ("ki", "kivabe", "chas", "mati", "sar", "sech", "poka", "rog", "dhan", "gom"),
    "te": ("ela", "panta", "nela", "neeru", "purugu", "tegulu", "vari", "mirapa"),
    "ta": ("eppadi", "payir", "man", "neer", "poochi", "noi", "nel", "thakkali"),
    "pa": ("kiven", "fasal", "kheti", "mitti", "khad", "paani", "keeda", "kanak", "jhoona"),
}


@dataclass(frozen=True)
class LanguageDetectionResult:
    language: str
    confidence: float
    script: str
    code_switched: bool = False


def detect_language(text: str, fallback: str = "en") -> LanguageDetectionResult:
    """Detect script-level or code-switched Indic language across AGROVANTA's 6 languages."""
    cleaned = (text or "").strip()
    if not cleaned:
        return LanguageDetectionResult(language=fallback, confidence=0.0, script="unknown")

    counts: dict[str, int] = {code: 0 for code in SCRIPT_RANGES}
    latin_count = 0

    for ch in cleaned:
        cp = ord(ch)
        if ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
            latin_count += 1
            continue
        for code, (start, end) in SCRIPT_RANGES.items():
            if start <= cp <= end:
                counts[code] += 1
                break

    total_letters = latin_count + sum(counts.values())
    if total_letters == 0:
        return LanguageDetectionResult(language=fallback, confidence=0.2, script="non_alphabetic")

    best_indic = max(counts, key=lambda k: counts[k])
    best_indic_count = counts[best_indic]

    if best_indic_count > 0:
        ratio = best_indic_count / total_letters
        code_switched = latin_count > 2 and ratio < 0.85
        return LanguageDetectionResult(
            language=best_indic,
            confidence=round(min(0.99, 0.55 + 0.45 * ratio), 3),
            script=best_indic,
            code_switched=code_switched,
        )

    tokens = set(re.findall(r"[a-z]+", cleaned.casefold()))
    best_roman = "en"
    best_hits = 0
    for code, hints in ROMANIZED_HINTS.items():
        hits = len(tokens & set(hints))
        if hits > best_hits:
            best_hits = hits
            best_roman = code

    if best_hits >= 2:
        return LanguageDetectionResult(
            language=best_roman,
            confidence=round(min(0.85, 0.45 + 0.12 * best_hits), 3),
            script="latin_romanized",
            code_switched=True,
        )

    return LanguageDetectionResult(
        language="en",
        confidence=round(min(0.95, 0.6 + 0.35 * (latin_count / total_letters)), 3),
        script="latin",
        code_switched=False,
    )
