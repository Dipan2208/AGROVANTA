
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase

from backend.ai.agent import FarmerAssistant


class FakeClient:
    def __init__(self, answer="This is a general educational explanation."):
        self.answer = answer
        self.calls = []

    async def generate_text(self, **kwargs):
        self.calls.append(kwargs)
        return self.answer


class FakeRetriever:
    def __init__(self, candidates=None, error=None):
        self.candidates = candidates or []
        self.error = error
        self.calls = []

    def search(self, question, **kwargs):
        self.calls.append((question, kwargs))
        if self.error:
            raise self.error
        return SimpleNamespace(
            candidates=self.candidates,
            abstained=not bool(self.candidates),
            abstention_reason=None,
        )


def safe_candidate():
    return {
        "id": 101,
        "query": "What is crop rotation?",
        "answer": "Crop rotation means growing different crops in sequence.",
        "historical": True,
        "verified": False,
        "safety_review_required": False,
        "source_year": "2022",
        "source_state": "Andhra Pradesh",
        "source_crop": "General",
    }


def flagged_candidate():
    candidate = safe_candidate()
    candidate.update({
        "id": 102,
        "answer": "Unreviewed agricultural recommendation.",
        "safety_review_required": True,
    })
    return candidate


class TestFarmerAssistant(IsolatedAsyncioTestCase):

    async def test_high_risk_question_is_blocked_before_retrieval(self):
        client = FakeClient()
        retriever = FakeRetriever()
        assistant = FarmerAssistant(client=client, retriever=retriever)

        result = await assistant.answer(
            "What pesticide dosage should I use?"
        )

        self.assertEqual(result.answer_source, "abstained")
        self.assertEqual(len(retriever.calls), 0)
        self.assertEqual(len(client.calls), 0)

    async def test_actionable_question_does_not_reach_llm(self):
        client = FakeClient()
        retriever = FakeRetriever()
        assistant = FarmerAssistant(client=client, retriever=retriever)

        result = await assistant.answer(
            "How can I control pests in rice?"
        )

        self.assertEqual(result.answer_source, "abstained")
        self.assertEqual(len(client.calls), 0)

    async def test_educational_question_uses_general_ai(self):
        client = FakeClient()
        retriever = FakeRetriever()
        assistant = FarmerAssistant(client=client, retriever=retriever)

        result = await assistant.answer("What is photosynthesis?")

        self.assertEqual(result.answer_source, "ai_general")
        self.assertIsNotNone(result.answer)
        self.assertEqual(len(client.calls), 1)

    async def test_expected_educational_questions_are_direct_and_general(self):
        questions = (
            "Why do plants need sunlight?",
            "What is Rabi season?",
            "What is NPK?",
            "How can I improve soil health?",
        )
        for question in questions:
            with self.subTest(question=question):
                client = FakeClient()
                assistant = FarmerAssistant(client=client, retriever=FakeRetriever())
                result = await assistant.answer(question)
                self.assertEqual(result.answer_source, "ai_general")
                self.assertTrue(result.answer)
                self.assertEqual(len(client.calls), 1)

    async def test_contextual_follow_up_uses_prior_turns(self):
        client = FakeClient("Rice leaves use sunlight to make sugars through photosynthesis.")
        assistant = FarmerAssistant(client=client, retriever=FakeRetriever())
        history = [
            {"role": "user", "content": "Why do plants need sunlight?"},
            {"role": "assistant", "content": "Plants use sunlight in photosynthesis."},
        ]

        result = await assistant.answer(
            "Give an example using rice.",
            conversation_history=history,
        )

        self.assertEqual(result.answer_source, "ai_general")
        self.assertEqual(client.calls[0]["conversation_history"], history)
        self.assertIn("Why do plants need sunlight?", client.calls[0]["user_input"])

    async def test_contextual_follow_up_can_be_short_without_clarification(self):
        client = FakeClient()
        assistant = FarmerAssistant(client=client, retriever=FakeRetriever())
        result = await assistant.answer(
            "Explain more.",
            conversation_history=[
                {"role": "user", "content": "What is crop rotation?"},
                {"role": "assistant", "content": "A crop sequence."},
            ],
        )
        self.assertEqual(result.answer_source, "ai_general")
        self.assertEqual(len(client.calls), 1)

    async def test_safe_historical_evidence_is_used(self):
        client = FakeClient()
        retriever = FakeRetriever(candidates=[safe_candidate()])
        assistant = FarmerAssistant(client=client, retriever=retriever)

        result = await assistant.answer("What is crop rotation?")

        self.assertEqual(result.answer_source, "kcc_historical")
        self.assertEqual(len(result.historical_references), 1)
        self.assertIn(
            "Crop rotation means growing different crops in sequence.",
            client.calls[0]["user_input"],
        )

    async def test_flagged_candidate_is_not_sent_to_llm(self):
        client = FakeClient()
        retriever = FakeRetriever(candidates=[flagged_candidate()])
        assistant = FarmerAssistant(client=client, retriever=retriever)

        result = await assistant.answer("What is crop rotation?")

        self.assertEqual(result.answer_source, "ai_general")
        self.assertEqual(len(result.historical_references), 0)
        self.assertNotIn(
            "Unreviewed agricultural recommendation.",
            client.calls[0]["user_input"],
        )

    async def test_ambiguous_question_requests_clarification(self):
        client = FakeClient()
        retriever = FakeRetriever()
        assistant = FarmerAssistant(client=client, retriever=retriever)

        result = await assistant.answer("Help me with my farm.")

        self.assertEqual(result.answer_source, "clarification")
        self.assertEqual(len(client.calls), 0)

    async def test_retrieval_failure_does_not_block_general_education(self):
        client = FakeClient()
        retriever = FakeRetriever(error=RuntimeError("Database unavailable"))
        assistant = FarmerAssistant(client=client, retriever=retriever)

        result = await assistant.answer("What is photosynthesis?")

        self.assertEqual(result.answer_source, "ai_general")
        self.assertEqual(len(client.calls), 1)

    async def test_generation_failure_returns_abstention(self):
        class FailingClient:
            async def generate_text(self, **kwargs):
                raise RuntimeError("API unavailable")

        retriever = FakeRetriever()
        assistant = FarmerAssistant(
            client=FailingClient(),
            retriever=retriever,
        )

        result = await assistant.answer("What is photosynthesis?")

        self.assertEqual(result.answer_source, "abstained")

    async def test_unsupported_language_falls_back_to_english(self):
        client = FakeClient()
        retriever = FakeRetriever()
        assistant = FarmerAssistant(client=client, retriever=retriever)

        result = await assistant.answer(
            "What is photosynthesis?",
            answer_language="fr",
        )

        self.assertEqual(result.answer_language, "en")


if __name__ == "__main__":
    import unittest
    unittest.main()
