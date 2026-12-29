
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
    instructions = " ".join(build_farmer_instructions("en").casefold().split())
    assert "kisan call centre (kcc) records" in instructions
    assert "historical, unverified context" in instructions
    assert "never as verified current recommendations" in instructions
    assert "only when relevant" in instructions


from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase

from backend.ai.agent import FarmerAssistant


class TestKCCProvenance(IsolatedAsyncioTestCase):
    class Client:
        async def generate_text(self, **kwargs):
            return "General explanation based on established science."

    class Retriever:
        def __init__(self, candidates):
            self.candidates = candidates

        def search(self, *args, **kwargs):
            return SimpleNamespace(candidates=self.candidates)

    async def test_historical_kcc_response_preserves_provenance(self):
        candidate = {
            "id": 1, "query": "How does crop rotation help?", "answer": "It diversifies crops.",
            "historical": True, "verified": False, "safety_review_required": False,
        }
        response = await FarmerAssistant(
            client=self.Client(), retriever=self.Retriever([candidate])
        ).answer("What is crop rotation?")
        self.assertEqual(response.answer_source, "kcc_historical")
        self.assertTrue(response.historical_references[0].historical)
        self.assertFalse(response.historical_references[0].verified)
        self.assertIn("historical", response.safety_notice.casefold())

    async def test_general_ai_response_is_not_marked_as_kcc(self):
        response = await FarmerAssistant(
            client=self.Client(), retriever=self.Retriever([])
        ).answer("What is photosynthesis?")
        self.assertEqual(response.answer_source, "ai_general")
        self.assertEqual(response.historical_references, [])


def test_unsupported_language_defaults_to_english():
    instructions = build_farmer_instructions("fr")

    assert "English" in instructions
