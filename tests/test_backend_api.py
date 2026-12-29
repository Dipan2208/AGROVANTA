import io
import os
import threading
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from starlette.datastructures import UploadFile
from starlette.requests import Request
from starlette.responses import JSONResponse

from backend.main import (
    APP_NAME,
    APP_VERSION,
    MAX_UPLOAD_BYTES,
    app,
    health,
    lifespan,
    predict,
    root,
)
from ml.image_classifier.inference import (
    ClassScore,
    InferenceDependencyError,
    ImageTooLargeError,
    InvalidImageError,
    ModelArtifactError,
    PredictionResult,
    UnsupportedImageError,
)


class StubPredictor:
    class_names = tuple(f"class_{index}" for index in range(38))

    def __init__(self) -> None:
        self.payload: bytes | None = None
        self.thread_id: int | None = None
        self.error: Exception | None = None

    def predict(self, image_bytes: bytes) -> PredictionResult:
        self.payload = image_bytes
        self.thread_id = threading.get_ident()
        if self.error is not None:
            raise self.error
        return PredictionResult(
            top_k=(ClassScore(class_index=0, label="class_0", score=0.8),)
        )


class BackendApiTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        app.state.predictor = None

    def make_request(self) -> Request:
        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/predict",
            "headers": [],
            "query_string": b"",
            "server": ("test", 80),
            "client": ("test", 1),
            "scheme": "http",
            "app": app,
        }
        return Request(scope)

    @staticmethod
    def make_upload(data: bytes) -> UploadFile:
        return UploadFile(filename="upload.bin", file=io.BytesIO(data))

    async def test_root_returns_application_metadata(self) -> None:
        response = await root()
        self.assertEqual(response.name, APP_NAME)
        self.assertEqual(response.version, APP_VERSION)
        self.assertEqual(response.docs_url, "/docs")

    async def test_health_reports_ready_and_unavailable_states(self) -> None:
        unavailable = await health(self.make_request())
        self.assertIsInstance(unavailable, JSONResponse)
        self.assertEqual(unavailable.status_code, 503)
        self.assertIn(b'"model_ready":false', unavailable.body)

        predictor = StubPredictor()
        app.state.predictor = predictor
        ready = await health(self.make_request())
        self.assertTrue(ready.model_ready)
        self.assertEqual(ready.available_classes, 38)

    async def test_lifespan_loads_predictor_and_releases_it(self) -> None:
        predictor = StubPredictor()
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}),
            patch("backend.main.DiseasePredictor", return_value=predictor) as loader,
        ):
            async with lifespan(app):
                self.assertIs(app.state.predictor, predictor)
            self.assertIsNone(app.state.predictor)
        loader.assert_called_once_with()

    async def test_lifespan_keeps_model_unready_on_artifact_failure(self) -> None:
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}),
            patch(
                "backend.main.DiseasePredictor",
                side_effect=ModelArtifactError("private path"),
            ),
        ):
            async with lifespan(app):
                response = await health(self.make_request())
                self.assertIsInstance(response, JSONResponse)
                self.assertEqual(response.status_code, 503)

    def test_swagger_documents_upload_scores_and_errors(self) -> None:
        self.assertEqual(app.docs_url, "/docs")
        prediction = app.openapi()["paths"]["/api/v1/predict"]["post"]
        request_content = prediction["requestBody"]["content"]
        self.assertIn("multipart/form-data", request_content)
        self.assertIn("uncalibrated softmax", prediction["description"])
        self.assertIn("abstains from confirming", prediction["description"])
        for status_code in ("400", "413", "415", "500", "503"):
            self.assertIn(status_code, prediction["responses"])

    async def test_prediction_is_bounded_threaded_and_closes_upload(self) -> None:
        predictor = StubPredictor()
        app.state.predictor = predictor
        caller_thread = threading.get_ident()
        upload = self.make_upload(b"image-bytes")

        response = await predict(self.make_request(), upload)

        self.assertEqual(response["score_kind"], "uncalibrated_softmax")
        self.assertTrue(response["abstained"])
        self.assertIsNone(response["predicted_class"])
        self.assertEqual(
            set(response),
            {
                "predicted_class",
                "score_kind",
                "abstained",
                "abstention_reason",
                "top_k",
                "quality_warnings",
                "ood_suspected",
                "max_score",
                "entropy",
                "inference_ms",
            },
        )
        self.assertIsInstance(response["inference_ms"], (int, float))
        self.assertGreaterEqual(response["inference_ms"], 0)
        self.assertEqual(
            response["top_k"],
            [{"class_index": 0, "label": "class_0", "score": 0.8}],
        )
        self.assertEqual(predictor.payload, b"image-bytes")
        self.assertNotEqual(predictor.thread_id, caller_thread)
        self.assertTrue(upload.file.closed)

    async def test_prediction_rejects_empty_and_oversized_uploads(self) -> None:
        app.state.predictor = StubPredictor()
        empty_upload = self.make_upload(b"")
        with self.assertRaises(HTTPException) as empty_error:
            await predict(self.make_request(), empty_upload)
        self.assertEqual(empty_error.exception.status_code, 400)
        self.assertTrue(empty_upload.file.closed)

        large_upload = self.make_upload(b"x" * (MAX_UPLOAD_BYTES + 1))
        with self.assertRaises(HTTPException) as large_error:
            await predict(self.make_request(), large_upload)
        self.assertEqual(large_error.exception.status_code, 413)
        self.assertTrue(large_upload.file.closed)

    async def test_prediction_maps_inference_errors_to_safe_statuses(self) -> None:
        cases = (
            (UnsupportedImageError("unsupported"), 415),
            (ImageTooLargeError("oversized"), 413),
            (InvalidImageError("invalid"), 400),
            (InferenceDependencyError("missing"), 503),
            (ModelArtifactError("private path"), 500),
        )
        for error, expected_status in cases:
            with self.subTest(error=type(error).__name__):
                predictor = StubPredictor()
                predictor.error = error
                app.state.predictor = predictor
                with self.assertRaises(HTTPException) as context:
                    await predict(
                        self.make_request(),
                        self.make_upload(b"image-bytes"),
                    )
                self.assertEqual(context.exception.status_code, expected_status)
                self.assertNotIn("private path", str(context.exception.detail))

    async def test_prediction_returns_503_when_model_is_unready(self) -> None:
        upload = self.make_upload(b"image-bytes")
        with self.assertRaises(HTTPException) as context:
            await predict(self.make_request(), upload)
        self.assertEqual(context.exception.status_code, 503)
        self.assertTrue(upload.file.closed)


if __name__ == "__main__":
    unittest.main()
