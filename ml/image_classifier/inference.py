"""Reusable, read-only inference for the fine-tuned plant disease classifier."""

from __future__ import annotations

import io
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import numpy as np
from PIL import Image, ImageStat, UnidentifiedImageError


IMAGE_SIZE = 160
EXPECTED_CLASS_COUNT = 38
TOP_K = 3
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 12_000_000
MIN_IMAGE_DIMENSION = 48
MAX_ASPECT_RATIO = 4.0
LOW_BRIGHTNESS_THRESHOLD = 42.0
HIGH_BRIGHTNESS_THRESHOLD = 242.0
LOW_SHARPNESS_THRESHOLD = 4.5
OOD_ENTROPY_THRESHOLD = 2.4
SUPPORTED_FORMATS = frozenset({"BMP", "JPEG", "PNG"})
SCORE_KIND = "uncalibrated_softmax"
ABSTENTION_REASON = "threshold_not_validated"

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = (
    _PROJECT_ROOT / "models" / "plant_disease_mobilenetv2_finetuned.keras"
)
DEFAULT_CLASS_NAMES_PATH = _PROJECT_ROOT / "models" / "class_names.json"


class InferenceError(Exception):
    """Base error for plant disease inference."""


class InvalidImageError(InferenceError):
    """Raised when image bytes are empty or cannot be decoded."""


class UnsupportedImageError(InvalidImageError):
    """Raised when an image format or frame layout is unsupported."""


class ImageTooLargeError(InvalidImageError):
    """Raised when an image exceeds the configured byte or pixel limit."""


class ModelArtifactError(InferenceError):
    """Raised when the model or class-name artifact is missing or invalid."""


class InferenceDependencyError(InferenceError):
    """Raised when TensorFlow is unavailable for inference."""


@dataclass(frozen=True)
class ClassScore:
    class_index: int
    label: str
    score: float

    def to_dict(self) -> dict[str, object]:
        return {
            "class_index": self.class_index,
            "label": self.label,
            "score": self.score,
        }


@dataclass(frozen=True)
class PredictionResult:
    top_k: tuple[ClassScore, ...]
    score_kind: str = SCORE_KIND
    abstained: bool = True
    abstention_reason: str = ABSTENTION_REASON
    predicted_class: Optional[str] = None
    quality_warnings: tuple[str, ...] = ()
    ood_suspected: bool = False
    max_score: Optional[float] = None
    entropy: Optional[float] = None

    def to_dict(self) -> dict[str, object]:
        return {
            "predicted_class": self.predicted_class,
            "score_kind": self.score_kind,
            "abstained": self.abstained,
            "abstention_reason": self.abstention_reason,
            "top_k": [item.to_dict() for item in self.top_k],
            "quality_warnings": list(self.quality_warnings),
            "ood_suspected": self.ood_suspected,
            "max_score": self.max_score,
            "entropy": self.entropy,
        }


def validate_class_names(class_names: object) -> tuple[str, ...]:
    if not isinstance(class_names, (list, tuple)):
        raise ModelArtifactError("Class names must be a list or tuple.")
    if len(class_names) != EXPECTED_CLASS_COUNT:
        raise ModelArtifactError(
            f"Expected {EXPECTED_CLASS_COUNT} class names; got {len(class_names)}."
        )
    if any(not isinstance(name, str) or not name for name in class_names):
        raise ModelArtifactError("Every class name must be a non-empty string.")
    if len(set(class_names)) != len(class_names):
        raise ModelArtifactError("Class names must be unique.")
    if tuple(class_names) != tuple(sorted(class_names)):
        raise ModelArtifactError(
            "Class-name order must match the sorted training label order."
        )
    return tuple(class_names)


def assess_rgb_quality(rgb_image: np.ndarray) -> tuple[str, ...]:
    """Return lightweight visual quality flags for an RGB uint8 image."""
    warnings: list[str] = []
    if rgb_image.ndim != 3 or rgb_image.shape[2] != 3:
        return ("invalid_channels",)

    height, width, _ = rgb_image.shape
    if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
        warnings.append("low_resolution")

    aspect = max(width / max(height, 1), height / max(width, 1))
    if aspect > MAX_ASPECT_RATIO:
        warnings.append("extreme_aspect_ratio")

    pil_img = Image.fromarray(rgb_image, mode="RGB")
    mean_luma = float(np.mean(ImageStat.Stat(pil_img.convert("L")).mean))
    if mean_luma < LOW_BRIGHTNESS_THRESHOLD:
        warnings.append("low_light")
    elif mean_luma > HIGH_BRIGHTNESS_THRESHOLD:
        warnings.append("overexposed")

    gray = rgb_image.astype(np.float32)
    luma = 0.299 * gray[:, :, 0] + 0.587 * gray[:, :, 1] + 0.114 * gray[:, :, 2]
    if luma.shape[0] > 2 and luma.shape[1] > 2:
        laplacian_approx = (
            luma[1:-1, :-2] + luma[1:-1, 2:] + luma[:-2, 1:-1] + luma[2:, 1:-1] - 4.0 * luma[1:-1, 1:-1]
        )
        sharpness = float(np.std(laplacian_approx))
        if sharpness < LOW_SHARPNESS_THRESHOLD:
            warnings.append("blurry_or_low_detail")

    return tuple(warnings)


def _shannon_entropy(probabilities: np.ndarray) -> float:
    clipped = np.clip(probabilities, 1e-12, 1.0)
    return float(-np.sum(clipped * np.log(clipped)))


def build_prediction_result(
    scores: object,
    class_names: object,
    *,
    quality_warnings: tuple[str, ...] = (),
) -> PredictionResult:
    labels = validate_class_names(class_names)
    probabilities = np.asarray(scores, dtype=np.float64)
    if probabilities.shape != (EXPECTED_CLASS_COUNT,):
        raise ModelArtifactError(
            "Model output must contain exactly "
            f"{EXPECTED_CLASS_COUNT} class scores."
        )
    if not np.all(np.isfinite(probabilities)):
        raise ModelArtifactError("Model output contains non-finite scores.")
    if np.any(probabilities < 0.0) or np.any(probabilities > 1.0):
        raise ModelArtifactError("Softmax scores must be in the range [0, 1].")
    if not np.isclose(np.sum(probabilities), 1.0, rtol=0.0, atol=1e-4):
        raise ModelArtifactError("Model output does not sum to one.")

    indices = np.argsort(-probabilities, kind="stable")[:TOP_K]
    top_k = tuple(
        ClassScore(
            class_index=int(index),
            label=labels[int(index)],
            score=float(probabilities[index]),
        )
        for index in indices
    )
    max_score = float(probabilities[indices[0]])
    entropy = _shannon_entropy(probabilities)
    ood_suspected = bool(
        entropy >= OOD_ENTROPY_THRESHOLD
        or max_score < 0.45
        or "blurry_or_low_detail" in quality_warnings
    )
    return PredictionResult(
        top_k=top_k,
        quality_warnings=quality_warnings,
        ood_suspected=ood_suspected,
        max_score=round(max_score, 6),
        entropy=round(entropy, 6),
    )


def _load_tensorflow() -> Any:
    try:
        import tensorflow as tf
    except ImportError as exc:
        raise InferenceDependencyError(
            "TensorFlow is required to preprocess images and run inference."
        ) from exc
    return tf


def _decode_rgb(
    image_bytes: bytes,
    *,
    max_image_bytes: int,
    max_image_pixels: int,
) -> np.ndarray:
    if not isinstance(image_bytes, bytes) or not image_bytes:
        raise InvalidImageError("Image input must be non-empty bytes.")
    if len(image_bytes) > max_image_bytes:
        raise ImageTooLargeError(
            f"Image exceeds the {max_image_bytes}-byte limit."
        )

    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            if image.format not in SUPPORTED_FORMATS:
                raise UnsupportedImageError(
                    "Supported image formats are JPEG, PNG, and BMP."
                )
            if getattr(image, "n_frames", 1) != 1:
                raise UnsupportedImageError(
                    "Animated or multi-frame images are not supported."
                )

            width, height = image.size
            if width <= 0 or height <= 0:
                raise InvalidImageError("Image dimensions must be positive.")
            if width * height > max_image_pixels:
                raise ImageTooLargeError(
                    f"Image exceeds the {max_image_pixels}-pixel limit."
                )

    except Image.DecompressionBombError as exc:
        raise ImageTooLargeError("Image exceeds Pillow's decompression limit.") from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise InvalidImageError("Image data is corrupt or unreadable.") from exc

    tf = _load_tensorflow()
    try:
        image = tf.io.decode_image(
            image_bytes,
            channels=3,
            expand_animations=False,
        )
    except tf.errors.InvalidArgumentError as exc:
        raise InvalidImageError("Image data is corrupt or unreadable.") from exc
    image.set_shape([None, None, 3])
    return np.asarray(image.numpy(), dtype=np.uint8)


def _validate_image_limits(
    max_image_bytes: int,
    max_image_pixels: int,
) -> None:
    if max_image_bytes <= 0 or max_image_pixels <= 0:
        raise ValueError("Image size limits must be positive.")


def preprocess_image(
    image_bytes: bytes,
    *,
    max_image_bytes: int = MAX_IMAGE_BYTES,
    max_image_pixels: int = MAX_IMAGE_PIXELS,
    return_quality: bool = False,
) -> np.ndarray | tuple[np.ndarray, tuple[str, ...]]:
    """Decode to RGB and resize to 160x160 without external normalization."""
    _validate_image_limits(max_image_bytes, max_image_pixels)
    rgb_image = _decode_rgb(
        image_bytes,
        max_image_bytes=max_image_bytes,
        max_image_pixels=max_image_pixels,
    )
    quality_warnings = assess_rgb_quality(rgb_image)
    tf = _load_tensorflow()
    image_tensor = tf.convert_to_tensor(rgb_image, dtype=tf.uint8)
    resized = tf.image.resize(
        image_tensor,
        (IMAGE_SIZE, IMAGE_SIZE),
        method="bilinear",
        antialias=False,
    )
    resized = tf.cast(resized, tf.float32)
    arr = np.asarray(resized.numpy(), dtype=np.float32)
    if return_quality:
        return arr, quality_warnings
    return arr


class DiseasePredictor:
    """Loads the fine-tuned model once and returns abstaining top-3 scores."""

    def __init__(
        self,
        model_path: Path | str = DEFAULT_MODEL_PATH,
        class_names_path: Path | str = DEFAULT_CLASS_NAMES_PATH,
        *,
        max_image_bytes: int = MAX_IMAGE_BYTES,
        max_image_pixels: int = MAX_IMAGE_PIXELS,
    ) -> None:
        _validate_image_limits(max_image_bytes, max_image_pixels)

        self._model_path = Path(model_path)
        self._class_names_path = Path(class_names_path)
        self._max_image_bytes = max_image_bytes
        self._max_image_pixels = max_image_pixels
        self.class_names = self._read_class_names(self._class_names_path)
        self._tf = _load_tensorflow()
        self._model = self._load_model(self._model_path)
        self._validate_model_shapes()

    @staticmethod
    def _read_class_names(path: Path) -> tuple[str, ...]:
        try:
            raw_class_names = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ModelArtifactError(
                f"Unable to read class-name artifact: {path}"
            ) from exc
        return validate_class_names(raw_class_names)

    def _load_model(self, path: Path) -> Any:
        if not path.is_file():
            raise ModelArtifactError(f"Model artifact does not exist: {path}")
        try:
            return self._tf.keras.models.load_model(path, compile=False)
        except (OSError, ValueError, TypeError, ImportError) as exc:
            raise ModelArtifactError(
                f"Unable to load model artifact: {path}"
            ) from exc

    def _validate_model_shapes(self) -> None:
        if tuple(self._model.input_shape) != (
            None,
            IMAGE_SIZE,
            IMAGE_SIZE,
            3,
        ):
            raise ModelArtifactError(
                "Model input shape must be (None, 160, 160, 3)."
            )
        if tuple(self._model.output_shape) != (
            None,
            EXPECTED_CLASS_COUNT,
        ):
            raise ModelArtifactError(
                "Model output shape must be (None, 38)."
            )
        if len(self.class_names) != self._model.output_shape[-1]:
            raise ModelArtifactError(
                "Class-name count does not match the model output dimension."
            )

    def predict(self, image_bytes: bytes) -> PredictionResult:
        image, quality_warnings = preprocess_image(
            image_bytes,
            max_image_bytes=self._max_image_bytes,
            max_image_pixels=self._max_image_pixels,
            return_quality=True,
        )
        batch = self._tf.convert_to_tensor(image[None, ...], dtype=self._tf.float32)
        output = self._model(batch, training=False)
        scores = np.asarray(output.numpy())
        if scores.shape != (1, EXPECTED_CLASS_COUNT):
            raise ModelArtifactError(
                "Model returned an unexpected prediction shape."
            )
        return build_prediction_result(
            scores[0],
            self.class_names,
            quality_warnings=quality_warnings,
        )