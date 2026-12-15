from __future__ import annotations

import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from fastapi import HTTPException
from starlette.requests import Request

from backend.ai.agent import FarmerAssistant
from backend.ai.schemas import FarmerAIResponse
from backend.main import (
    AskRequest,
    TranslationRequest,
    app,
    chat_agrovanta,
    chat_agrovanta_stream,
    chat_status,
    crop_doctor_analyze,
    lifespan,
    translate_agrovanta,
)


class StubPredictor:
    class_names = ("class_0", "class_1")


class BackendChatTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        app.state.predictor = None
        app.state.kcc_retriever = None
        app.state.ai_client = None
        app.state.farmer_assistant = None

    @staticmethod
    def make_request() -> Request:
        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/chat",
            "headers": [],
            "query_string": b"",
            "server": ("test", 80),
            "client": ("test", 1),
            "scheme": "http",
            "app": app,
        }
        return Request(scope)

    def test_chat_request_accepts_language_field_alias(self) -> None:
        payload = AskRequest.model_validate(
            {"question": "What is photosynthesis?", "language": "bn"}
        )
        self.assertEqual(payload.answer_language, "bn")

    async def test_lifespan_starts_without_gemini_and_keeps_existing_services(self) -> None:
        retriever = Mock()
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}),
            patch("backend.main.KCCRetriever", return_value=retriever),
            patch("backend.main.DiseasePredictor", return_value=StubPredictor()),
            patch("backend.main.GeminiTextClient") as client_factory,
        ):
            async with lifespan(app):
                self.assertIsInstance(app.state.predictor, StubPredictor)
                self.assertIs(app.state.kcc_retriever, retriever)
                self.assertIsNone(app.state.ai_client)
                self.assertIsNone(app.state.farmer_assistant)

            client_factory.assert_not_called()
        self.assertIsNone(app.state.predictor)
        self.assertIsNone(app.state.kcc_retriever)

    async def test_lifespan_initializes_ai_and_closes_client_on_shutdown(self) -> None:
        retriever = Mock()

        async def close_client() -> None:
            self.assertIs(app.state.kcc_retriever, retriever)
            self.assertIsNotNone(app.state.farmer_assistant)

        client = Mock()
        client.close = AsyncMock(side_effect=close_client)
        with (
            patch.dict(
                os.environ,
                {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"},
            ),
            patch("backend.main.KCCRetriever", return_value=retriever),
            patch("backend.main.DiseasePredictor", return_value=StubPredictor()),
            patch("backend.main.GeminiTextClient", return_value=client) as factory,
        ):
            async with lifespan(app):
                self.assertIs(app.state.ai_client, client)
                self.assertIsInstance(app.state.farmer_assistant, FarmerAssistant)
                self.assertIs(app.state.farmer_assistant.retriever, retriever)
                factory.assert_called_once_with()

            client.close.assert_awaited_once_with()
        self.assertIsNone(app.state.ai_client)
        self.assertIsNone(app.state.farmer_assistant)

    async def test_incomplete_configuration_leaves_ai_unavailable(self) -> None:
        for environment in (
            {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": ""},
            {"GEMINI_API_KEY": "", "GEMINI_MODEL": "test-model"},
        ):
            with self.subTest(environment=environment):
                with (
                    patch.dict(os.environ, environment),
                    patch("backend.main.KCCRetriever", return_value=Mock()),
                    patch("backend.main.DiseasePredictor", return_value=StubPredictor()),
                    patch("backend.main.GeminiTextClient") as client_factory,
                ):
                    async with lifespan(app):
                        self.assertIsNone(app.state.ai_client)
                        self.assertIsNone(app.state.farmer_assistant)
                    client_factory.assert_not_called()

    async def test_ai_initialization_failure_does_not_block_application_start(self) -> None:
        with (
            patch.dict(
                os.environ,
                {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"},
            ),
            patch("backend.main.KCCRetriever", return_value=Mock()),
            patch("backend.main.DiseasePredictor", return_value=StubPredictor()),
            patch(
                "backend.main.GeminiTextClient",
                side_effect=RuntimeError("private initialization detail"),
            ),
        ):
            async with lifespan(app):
                self.assertIsInstance(app.state.predictor, StubPredictor)
                self.assertIsNone(app.state.ai_client)
                self.assertIsNone(app.state.farmer_assistant)

    async def test_chat_returns_structured_503_when_ai_is_unavailable(self) -> None:
        app.state.farmer_assistant = None
        with self.assertRaises(HTTPException) as context:
            await chat_agrovanta(
                self.make_request(),
                AskRequest(question="What is crop rotation?"),
            )
        self.assertEqual(context.exception.status_code, 503)
        self.assertEqual(
            context.exception.detail,
            {
                "code": "ai_service_unavailable",
                "message": "The AI chat service is not configured or available.",
            },
        )

    async def test_chat_status_reports_assistant_configuration(self) -> None:
        app.state.farmer_assistant = object()
        self.assertTrue((await chat_status(self.make_request())).assistant_configured)

        app.state.farmer_assistant = None
        self.assertFalse((await chat_status(self.make_request())).assistant_configured)

    async def test_translation_passes_source_and_target_language_to_ai_client(self) -> None:
        client = SimpleNamespace(
            generate_text=AsyncMock(return_value="நெல் எப்படி வளர்ப்பது?")
        )
        app.state.ai_client = client

        response = await translate_agrovanta(
            self.make_request(),
            TranslationRequest(
                text="How do I grow rice?",
                source_language="en",
                target_language="ta",
            ),
        )

        self.assertEqual(response.translated_text, "நெல் எப்படி வளர்ப்பது?")
        self.assertEqual(response.target_language, "ta")
        self.assertTrue(response.machine_translated)
        client.generate_text.assert_awaited_once()
        self.assertIn("from English into Tamil", client.generate_text.await_args.kwargs["instructions"])

    async def test_translation_detects_source_when_none_is_selected(self) -> None:
        client = SimpleNamespace(generate_text=AsyncMock(return_value="Hello"))
        app.state.ai_client = client

        await translate_agrovanta(
            self.make_request(),
            TranslationRequest(text="வணக்கம்", target_language="en"),
        )

        self.assertIn(
            "Detect the source language",
            client.generate_text.await_args.kwargs["instructions"],
        )

    async def test_translation_returns_structured_503_when_ai_is_unavailable(self) -> None:
        app.state.ai_client = None
        with self.assertRaises(HTTPException) as context:
            await translate_agrovanta(
                self.make_request(),
                TranslationRequest(text="Hello", target_language="hi"),
            )
        self.assertEqual(context.exception.status_code, 503)

    async def test_crop_doctor_uses_configured_ai_without_confirming_diagnosis(self) -> None:
        client = SimpleNamespace(
            generate_text=AsyncMock(
                return_value="A likely visual issue may need expert review."
            )
        )
        app.state.ai_client = client

        response = await crop_doctor_analyze(
            self.make_request(),
            image=None,
            question="The leaf has yellow spots.",
            answer_language="en",
            candidate_labels="Tomato___Early_blight",
            field_context="Vegetative stage",
        )

        self.assertEqual(
            response["answer"],
            "A likely visual issue may need expert review.",
        )
        self.assertFalse(response["diagnosis_confirmed"])
        self.assertFalse(response["verified"])
        client.generate_text.assert_awaited_once()

    async def test_chat_passes_all_fields_and_returns_validated_response(self) -> None:
        response = FarmerAIResponse(
            answer="Crop rotation means growing crops in sequence.",
            answer_source="ai_general",
            answer_language="te",
        )
        assistant = SimpleNamespace(answer=AsyncMock(return_value=response))
        app.state.farmer_assistant = assistant
        payload = AskRequest(
            question="  What is crop rotation?  ",
            answer_language="te",
            query_language="en",
            crop="rice",
            state="Punjab",
            district="Ludhiana",
            season="kharif",
            category="Cereal",
            query_type="General Information",
            original_question="Original question?",
            conversation_history=[],
        )

        actual = await chat_agrovanta(self.make_request(), payload)

        self.assertIsInstance(actual, FarmerAIResponse)
        self.assertEqual(actual.answer, response.answer)
        assistant.answer.assert_awaited_once_with(
            "What is crop rotation?",
            original_question="Original question?",
            answer_language="te",
            query_language="en",
            crop="rice",
            state="Punjab",
            district="Ludhiana",
            season="kharif",
            category="Cereal",
            query_type="General Information",
            conversation_history=[],
        )

    async def test_stream_endpoint_sends_tokens_then_final_response(self) -> None:
        response = FarmerAIResponse(
            answer="A direct explanation.",
            answer_source="ai_general",
        )

        async def answer(question: str, **kwargs):
            await kwargs["on_token"]("A direct ")
            await kwargs["on_token"]("explanation.")
            return response

        app.state.farmer_assistant = SimpleNamespace(answer=answer)
        stream = await chat_agrovanta_stream(
            self.make_request(),
            AskRequest(question="Why do plants need sunlight?"),
        )
        chunks = [chunk async for chunk in stream.body_iterator]
        body = "".join(chunk.decode() if isinstance(chunk, bytes) else chunk for chunk in chunks)

        self.assertIn('event: token\ndata: {"text": "A direct "}', body)
        self.assertIn('event: token\ndata: {"text": "explanation."}', body)
        self.assertIn('event: complete\ndata:', body)


if __name__ == "__main__":
    unittest.main()
