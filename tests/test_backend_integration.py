import io
import os
import unittest
from unittest.mock import patch

from PIL import Image
from starlette.datastructures import UploadFile
from starlette.requests import Request

from backend.main import app, lifespan, predict


class BackendPredictionIntegrationTests(unittest.IsolatedAsyncioTestCase):
    @staticmethod
    def make_request() -> Request:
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
    def make_image_upload() -> UploadFile:
        image = Image.new("RGB", (192, 128), color=(72, 128, 48))
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return UploadFile(filename="plant.png", file=io.BytesIO(buffer.getvalue()))

    async def test_prediction_endpoint_uses_real_model_and_abstains(self) -> None:
        with patch.dict(os.environ, {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}):
            async with lifespan(app):
                predictor = app.state.predictor
                self.assertIsNotNone(predictor)
                upload = self.make_image_upload()

                response = await predict(self.make_request(), upload)

                self.assertEqual(len(response["top_k"]), 3)
                self.assertEqual(response["score_kind"], "uncalibrated_softmax")
                self.assertTrue(response["abstained"])
                self.assertIsNone(response["predicted_class"])
                self.assertTrue(
                    all(
                        item["label"] in predictor.class_names
                        for item in response["top_k"]
                    )
                )
                self.assertTrue(upload.file.closed)

        self.assertIsNone(app.state.predictor)


if __name__ == "__main__":
    unittest.main()
