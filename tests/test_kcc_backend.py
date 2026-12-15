from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from backend.main import AskRequest, app, ask_agrovanta
from knowledge_base.kcc.retrieval import KCCRetriever, RetrievalResult, SOURCE
from starlette.requests import Request


class KCCBackendTests(unittest.IsolatedAsyncioTestCase):
    def make_request(self) -> Request:
        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/ask",
            "headers": [],
            "query_string": b"",
            "server": ("test", 80),
            "client": ("test", 1),
            "scheme": "http",
            "app": app,
        }
        return Request(scope)

    async def test_unapproved_or_unloaded_kcc_index_returns_explicit_abstention(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            previous = getattr(app.state, "kcc_retriever", None)
            app.state.kcc_retriever = KCCRetriever(
                Path(temp_dir) / "not-created.sqlite3",
                enabled=False,
            )
            try:
                response = await ask_agrovanta(
                    self.make_request(),
                    AskRequest(
                        question="What is happening to my crop?",
                        answer_language="en",
                    ),
                )
            finally:
                app.state.kcc_retriever = previous

        self.assertTrue(response.abstained)
        self.assertEqual(response.abstention_reason, "license_gate_closed")
        self.assertEqual(response.candidates, [])
        self.assertIn("historical", response.notice.casefold())

    async def test_enabled_service_without_index_returns_explicit_abstention(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            previous = getattr(app.state, "kcc_retriever", None)
            app.state.kcc_retriever = KCCRetriever(
                Path(temp_dir) / "not-created.sqlite3",
                enabled=True,
            )
            try:
                response = await ask_agrovanta(
                    self.make_request(),
                    AskRequest(question="What is happening to my crop?"),
                )
            finally:
                app.state.kcc_retriever = previous

        self.assertTrue(response.abstained)
        self.assertEqual(response.abstention_reason, "knowledge_base_not_loaded")
        self.assertEqual(response.candidates, [])

    async def test_retrieved_candidate_preserves_provenance_in_api_response(self) -> None:
        candidate = {
            "id": "test-pair-1",
            "query": "test-only original question",
            "answer": "test-only historical answer",
            "query_lang": "en",
            "answer_lang": "hi",
            "state": "TEST STATE",
            "district": "TEST DISTRICT",
            "crop": "Test crop",
            "category": None,
            "query_type": None,
            "season": None,
            "year": 2023,
            "month": None,
            "dup_count": 1,
            "retrieved_at": "2026-01-01T00:00:00+00:00",
            "source_dataset": "judicialmind/KCC-Pairs",
            "source_record_id": "test-pair-1",
            "source_year": 2023,
            "source_state": "TEST STATE",
            "source_district": "TEST DISTRICT",
            "source_crop": "Test crop",
            "source_query_type": None,
            "query_language": "en",
            "answer_language": "hi",
            "historical": True,
            "verified": False,
            "safety_flags": [],
            "licence": "CC BY-NC-SA 4.0",
            "historical_unverified": True,
            "safety_review_required": False,
            "source": SOURCE,
        }

        class StubRetriever:
            def search(self, question: str, **filters: object) -> RetrievalResult:
                self.filters = filters
                return RetrievalResult(False, None, [candidate])

        previous = getattr(app.state, "kcc_retriever", None)
        stub = StubRetriever()
        app.state.kcc_retriever = stub
        try:
            response = await ask_agrovanta(
                self.make_request(),
                AskRequest(
                    question="test-only question",
                    query_language="en",
                    category="Vegetable",
                    query_type="General Information",
                ),
            )
        finally:
            app.state.kcc_retriever = previous

        self.assertFalse(response.abstained)
        self.assertEqual(response.candidates[0].answer, "test-only historical answer")
        self.assertEqual(
            response.candidates[0].source.dataset_license,
            SOURCE["dataset_license"],
        )
        self.assertEqual(stub.filters["query_language"], "en")
        self.assertEqual(stub.filters["category"], "Vegetable")
        self.assertEqual(stub.filters["query_type"], "General Information")

    async def test_blank_question_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            AskRequest(question="   ")


if __name__ == "__main__":
    unittest.main()
