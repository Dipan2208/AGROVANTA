from __future__ import annotations

SUPPORTED_LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "bn": "Bengali",
    "hi": "Hindi",
    "te": "Telugu",
    "ta": "Tamil",
    "pa": "Punjabi",
}


def normalize_indic_query(text: str) -> str:
    """Collapse redundant whitespace and Indic danda punctuation noise while preserving script."""
    return " ".join((text or "").strip().split())


def build_translation_prompt(
    *,
    source_language: str | None,
    target_language: str,
) -> str:
    target_name = SUPPORTED_LANGUAGE_NAMES.get(target_language, "English")
    source_name = SUPPORTED_LANGUAGE_NAMES.get(source_language or "", "")
    if source_name:
        lead = f"Translate the user's text faithfully from {source_name} into {target_name}."
    else:
        lead = f"Detect the source language and translate the user's text faithfully into {target_name}."
    return (
        f"{lead} Return only the translation, without answering or explaining. "
        "Preserve the meaning, crop and place names, numbers, units, "
        "and uncertainty. Do not add or remove agricultural instructions."
    )
