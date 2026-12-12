import io
import unittest
from unittest.mock import patch

import numpy as np
import tensorflow as tf
from PIL import Image

from ml.image_classifier.inference import (
    ABSTENTION_REASON,
    EXPECTED_CLASS_COUNT,
    SCORE_KIND,
    TOP_K,
    ImageTooLargeError,
    InvalidImageError,
    ModelArtifactError,
    UnsupportedImageError,
    DiseasePredictor,
    build_prediction_result,
    preprocess_image,
    validate_class_names,
)


class ImageClassifierInferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.class_names = tuple(
            f"Class_{index:02d}" for index in range(EXPECTED_CLASS_COUNT)
        )

    @staticmethod
    def make_image_bytes(
        image_format="PNG",
        mode="RGB",
        size=(24, 16),
    ) -> bytes:
        image = Image.new(mode, size, color=128)
        buffer = io.BytesIO()
        image.save(buffer, format=image_format)
        return buffer.getvalue()

    @staticmethod
    def make_oriented_jpeg_bytes() -> bytes:
        image = Image.new("RGB", (16, 8))
        for x in range(image.width):
            color = (255, 0, 0) if x < image.width // 2 else (0, 0, 255)
            for y in range(image.height):
                image.putpixel((x, y), color)

        exif = Image.Exif()
        exif[274] = 6
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", exif=exif, quality=100)
        return buffer.getvalue()

    @staticmethod
    def training_preprocess(image_bytes: bytes) -> np.ndarray:
        image = tf.io.decode_image(
            image_bytes,
            channels=3,
            expand_animations=False,
        )
        image.set_shape([None, None, 3])
        image = tf.image.resize(image, [160, 160])
        return tf.cast(image, tf.float32).numpy()

    def test_preprocessing_matches_training_decoder(self) -> None:
        for image_bytes in (
            self.make_image_bytes("JPEG"),
            self.make_image_bytes("PNG", mode="L"),
            self.make_image_bytes("PNG", mode="RGBA"),
            self.make_image_bytes("BMP"),
        ):
            with self.subTest(image_format=image_bytes[:8]):
                np.testing.assert_array_equal(
                    preprocess_image(image_bytes),
                    self.training_preprocess(image_bytes),
                )

    def test_exif_orientation_is_not_applied_separately(self) -> None:
        image_bytes = self.make_oriented_jpeg_bytes()
        np.testing.assert_array_equal(
            preprocess_image(image_bytes),
            self.training_preprocess(image_bytes),
        )

    def test_preprocesses_supported_images_to_rgb_model_shape(self) -> None:
        for image_bytes in (
            self.make_image_bytes("JPEG"),
            self.make_image_bytes("PNG", mode="L"),
            self.make_image_bytes("PNG", mode="RGBA"),
            self.make_image_bytes("BMP"),
        ):
            with self.subTest(image_bytes=image_bytes[:8]):
                result = preprocess_image(image_bytes)
                self.assertEqual(result.shape, (160, 160, 3))
                self.assertEqual(result.dtype, np.float32)
                self.assertGreaterEqual(float(result.min()), 0.0)
                self.assertLessEqual(float(result.max()), 255.0)

    def test_rejects_empty_corrupt_and_unsupported_inputs(self) -> None:
        with self.assertRaises(InvalidImageError):
            preprocess_image(b"")
        with self.assertRaises(InvalidImageError):
            preprocess_image(b"not an image")
        with self.assertRaises(UnsupportedImageError):
            preprocess_image(self.make_image_bytes("GIF"))

    def test_rejects_animated_png(self) -> None:
        first_frame = Image.new("RGBA", (8, 8), color=(255, 0, 0, 255))
        second_frame = Image.new("RGBA", (8, 8), color=(0, 0, 255, 255))
        buffer = io.BytesIO()
        first_frame.save(
            buffer,
            format="PNG",
            save_all=True,
            append_images=[second_frame],
            duration=100,
            loop=0,
        )

        with self.assertRaises(UnsupportedImageError):
            preprocess_image(buffer.getvalue())

    def test_rejects_inputs_over_byte_and_pixel_limits(self) -> None:
        image_bytes = self.make_image_bytes(size=(16, 16))
        with self.assertRaises(ImageTooLargeError):
            preprocess_image(image_bytes, max_image_bytes=len(image_bytes) - 1)

        large_image = self.make_image_bytes(size=(20, 20))
        with self.assertRaises(ImageTooLargeError):
            preprocess_image(large_image, max_image_pixels=399)

    def test_rejects_non_positive_limits_before_decoding(self) -> None:
        with patch(
            "ml.image_classifier.inference._load_tensorflow"
        ) as load_tensorflow:
            with self.assertRaises(ValueError):
                preprocess_image(b"invalid", max_image_bytes=0)
            with self.assertRaises(ValueError):
                preprocess_image(b"invalid", max_image_pixels=-1)
            load_tensorflow.assert_not_called()

        with self.assertRaises(ValueError):
            DiseasePredictor(max_image_bytes=0)

    def test_class_names_must_preserve_training_order_and_be_unique(self) -> None:
        self.assertEqual(
            validate_class_names(list(self.class_names)),
            self.class_names,
        )
        with self.assertRaises(ModelArtifactError):
            validate_class_names(list(reversed(self.class_names)))
        with self.assertRaises(ModelArtifactError):
            validate_class_names(list(self.class_names[:-1]))
        duplicate_names = list(self.class_names)
        duplicate_names[-1] = duplicate_names[0]
        with self.assertRaises(ModelArtifactError):
            validate_class_names(duplicate_names)

    def test_result_helper_rejects_invalid_class_mappings(self) -> None:
        scores = np.full(EXPECTED_CLASS_COUNT, 1 / EXPECTED_CLASS_COUNT)
        reversed_names = tuple(reversed(self.class_names))
        duplicate_names = list(self.class_names)
        duplicate_names[-1] = duplicate_names[0]

        with self.assertRaises(ModelArtifactError):
            build_prediction_result(scores, reversed_names)
        with self.assertRaises(ModelArtifactError):
            build_prediction_result(scores, duplicate_names)

    def test_result_maps_top_three_indices_and_always_abstains(self) -> None:
        scores = np.full(EXPECTED_CLASS_COUNT, 0.001, dtype=np.float64)
        scores[7] = 0.70
        scores[2] = 0.20
        scores[13] = 0.066
        scores /= scores.sum()

        result = build_prediction_result(scores, self.class_names)

        self.assertEqual(len(result.top_k), TOP_K)
        self.assertEqual(
            [item.class_index for item in result.top_k],
            [7, 2, 13],
        )
        self.assertEqual(result.top_k[0].label, self.class_names[7])
        self.assertEqual(result.score_kind, SCORE_KIND)
        self.assertTrue(result.abstained)
        self.assertEqual(result.abstention_reason, ABSTENTION_REASON)
        self.assertIsNone(result.predicted_class)
        self.assertIsNone(result.to_dict()["predicted_class"])

    def test_rejects_invalid_model_scores(self) -> None:
        with self.assertRaises(ModelArtifactError):
            build_prediction_result(
                np.zeros(EXPECTED_CLASS_COUNT),
                self.class_names,
            )

        invalid_scores = np.full(EXPECTED_CLASS_COUNT, 1 / EXPECTED_CLASS_COUNT)
        invalid_scores[0] = np.nan
        with self.assertRaises(ModelArtifactError):
            build_prediction_result(invalid_scores, self.class_names)

        with self.assertRaises(ModelArtifactError):
            build_prediction_result(
                np.full(EXPECTED_CLASS_COUNT - 1, 1.0 / EXPECTED_CLASS_COUNT),
                self.class_names,
            )


if __name__ == "__main__":
    unittest.main()
