"""Multilingual NLP utilities for AGROVANTA (language, intent, entity & follow-up resolution)."""

from .language_detection import LanguageDetectionResult, detect_language
from .intent_classifier import QueryClassification, classify_agricultural_query, resolve_follow_up_context
from .translation import build_translation_prompt, normalize_indic_query

__all__ = [
    "LanguageDetectionResult",
    "detect_language",
    "QueryClassification",
    "classify_agricultural_query",
    "resolve_follow_up_context",
    "build_translation_prompt",
    "normalize_indic_query",
]
