from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase

from backend.ai.agent import FarmerAssistant


class FakeClient:
    def __init__(self, answer="This is a clear educational explanation."):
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

        result = await assistant.answer("What pesticide dosage should I use?")

        self.assertEqual(result.answer_source, "abstained")
        self.assertEqual(len(retriever.calls), 0)
        self.assertEqual(len(client.calls), 0)

    async def test_chemical_mixing_is_blocked_before_retrieval(self):
        client = FakeClient()
        retriever = FakeRetriever()
        assistant = FarmerAssistant(client=client, retriever=retriever)

        result = await assistant.answer("Can I mix two chemicals together for spraying?")

        self.assertEqual(result.answer_source, "abstained")
        self.assertEqual(len(client.calls), 0)

    async def test_broad_agricultural_and_ipm_questions_are_answered(self):
        questions = (
            "Why do plants need sunlight?",
            "What is photosynthesis?",
            "What is Rabi cropping?",
            "How can I improve soil fertility?",
            "Why are my leaves turning yellow?",
            "How can I manage pests in rice using IPM?",
        )
        for question in questions:
            with self.subTest(question=question):
                client = FakeClient()
                assistant = FarmerAssistant(client=client, retriever=FakeRetriever())
                result = await assistant.answer(question)
                self.assertEqual(result.answer_source, "ai_general")
                self.assertTrue(result.answer)
                self.assertEqual(len(client.calls), 1)

    async def test_contextual_follow_up_resolves_topic_and_entities(self):
        client = FakeClient("For rice, Kharif sowing begins with monsoon onset.")
        assistant = FarmerAssistant(client=client, retriever=FakeRetriever())
        history = [
            {"role": "user", "content": "What is Rabi cropping?"},
            {"role": "assistant", "content": "Rabi crops are winter-sown crops like wheat."},
        ]

        result = await assistant.answer(
            "What about rice?",
            conversation_history=history,
        )

        self.assertEqual(result.answer_source, "ai_general")
        self.assertEqual(client.calls[0]["conversation_history"], history)
        self.assertIn("What is Rabi cropping?", client.calls[0]["user_input"])
        self.assertIn("rice", result.nlp_metadata.detected_crops)

    async def test_example_request_is_follow_up(self):
        history = [
            {"role": "user", "content": "Explain crop rotation."},
            {"role": "assistant", "content": "It means changing crops in sequence."},
        ]
        client = FakeClient()
        result = await FarmerAssistant(client=client, retriever=FakeRetriever()).answer(
            "Give me an example using rice.", conversation_history=history
        )
        self.assertIn("Explain crop rotation.", client.calls[0]["user_input"])
        self.assertTrue(result.nlp_metadata.is_follow_up)

    async def test_independent_question_does_not_inherit_unrelated_topic(self):
        history = [
            {"role": "user", "content": "Explain crop rotation."},
            {"role": "assistant", "content": "It means changing crops in sequence."},
        ]
        client = FakeClient()
        result = await FarmerAssistant(client=client, retriever=FakeRetriever()).answer(
            "What is photosynthesis?", conversation_history=history
        )
        self.assertNotIn("RESOLVED CONVERSATION TOPIC:\\nExplain crop rotation", client.calls[0]["user_input"])
        self.assertFalse(result.nlp_metadata.is_follow_up)

    async def test_short_independent_question_does_not_inherit_topic(self):
        history = [
            {"role": "user", "content": "Explain crop rotation."},
            {"role": "assistant", "content": "It means changing crops in sequence."},
        ]
        client = FakeClient()
        await FarmerAssistant(client=client, retriever=FakeRetriever()).answer(
            "Define pH.", conversation_history=history
        )
        self.assertIn("RESOLVED CONVERSATION TOPIC:\nDefine pH.", client.calls[0]["user_input"])
        self.assertNotIn("Explain crop rotation. — Follow-up:", client.calls[0]["user_input"])
        self.assertFalse(client.calls[0]["user_input"].split("Intent: ", 1)[1].startswith("conversational_followup"))

    async def test_pronoun_follow_up_uses_context_without_cue_phrase(self):
        history = [
            {"role": "user", "content": "Explain crop rotation."},
            {"role": "assistant", "content": "It means changing crops in sequence."},
        ]
        client = FakeClient()
        result = await FarmerAssistant(client=client, retriever=FakeRetriever()).answer(
            "How does it help soil?", conversation_history=history
        )
        self.assertIn("Explain crop rotation.", client.calls[0]["user_input"])
        self.assertTrue(result.nlp_metadata.is_follow_up)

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

    async def test_vague_greeting_requests_clarification(self):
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

        assistant = FarmerAssistant(
            client=FailingClient(),
            retriever=FakeRetriever(),
        )

        result = await assistant.answer("What is photosynthesis?")

        self.assertEqual(result.answer_source, "abstained")

    async def test_unsupported_language_falls_back_to_english(self):
        client = FakeClient()
        assistant = FarmerAssistant(client=client, retriever=FakeRetriever())

        result = await assistant.answer(
            "What is photosynthesis?",
            answer_language="fr",
        )

        self.assertEqual(result.answer_language, "en")


if __name__ == "__main__":
    import unittest
    unittest.main()
