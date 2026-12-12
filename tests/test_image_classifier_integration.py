import io
import unittest

from PIL import Image

from ml.image_classifier.inference import (
    ABSTENTION_REASON,
    DEFAULT_CLASS_NAMES_PATH,
    DEFAULT_MODEL_PATH,
    SCORE_KIND,
    DiseasePredictor,
)


class FineTunedModelIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.predictor = DiseasePredictor()

    @staticmethod
    def make_image_bytes() -> bytes:
        image = Image.new("RGB", (192, 128), color=(72, 128, 48))
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    def test_default_paths_select_finetuned_model_and_class_map(self) -> None:
        self.assertEqual(
            DEFAULT_MODEL_PATH.name,
            "plant_disease_mobilenetv2_finetuned.keras",
        )
        self.assertEqual(DEFAULT_CLASS_NAMES_PATH.name, "class_names.json")
        self.assertEqual(len(self.predictor.class_names), 38)

    def test_real_model_returns_finite_top_three_and_abstains(self) -> None:
        result = self.predictor.predict(self.make_image_bytes())

        self.assertEqual(len(result.top_k), 3)
        self.assertEqual(result.score_kind, SCORE_KIND)
        self.assertTrue(result.abstained)
        self.assertEqual(result.abstention_reason, ABSTENTION_REASON)
        self.assertIsNone(result.predicted_class)
        self.assertEqual(
            sorted((item.score for item in result.top_k), reverse=True),
            [item.score for item in result.top_k],
        )
        for item in result.top_k:
            self.assertGreaterEqual(item.score, 0.0)
            self.assertLessEqual(item.score, 1.0)
            self.assertTrue(item.label)

    def test_repeated_predictions_reuse_the_loaded_model(self) -> None:
        model = self.predictor._model

        self.predictor.predict(self.make_image_bytes())
        self.predictor.predict(self.make_image_bytes())

        self.assertIs(self.predictor._model, model)


if __name__ == "__main__":
    unittest.main()
