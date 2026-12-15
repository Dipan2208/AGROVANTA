
from backend.ai.prompts import (
    SUPPORTED_LANGUAGES,
    build_farmer_instructions,
)


def test_supported_languages():
    assert "en" in SUPPORTED_LANGUAGES
    assert "hi" in SUPPORTED_LANGUAGES
    assert "te" in SUPPORTED_LANGUAGES
    assert "bn" in SUPPORTED_LANGUAGES
    assert "ta" in SUPPORTED_LANGUAGES
    assert "pa" in SUPPORTED_LANGUAGES


def test_english_instructions():
    instructions = build_farmer_instructions("en")

    assert "English" in instructions
    assert "farmer safety" in instructions.lower()


def test_hindi_instructions():
    instructions = build_farmer_instructions("hi")

    assert "Hindi" in instructions


def test_historical_kcc_safety_rule():
    instructions = build_farmer_instructions("en")
    normalized = " ".join(instructions.split())

    assert "historical Kisan Call Centre records" in normalized
    assert "verified current agricultural recommendations" in normalized


def test_unsupported_language_defaults_to_english():
    instructions = build_farmer_instructions("fr")

    assert "English" in instructions
