from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from time import perf_counter
from typing import AsyncIterator, Literal

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from ml.image_classifier.inference import (
    MAX_IMAGE_BYTES,
    DiseasePredictor,
    ImageTooLargeError,
    InferenceDependencyError,
    InvalidImageError,
    ModelArtifactError,
    UnsupportedImageError,
)


APP_NAME = "AGROVANTA"
APP_VERSION = "0.1.0"
MAX_UPLOAD_BYTES = MAX_IMAGE_BYTES
LOCAL_FRONTEND_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

logger = logging.getLogger(__name__)


class WelcomeResponse(BaseModel):
    name: str = Field(description="Application name.")
    version: str = Field(description="Application version.")
    message: str = Field(description="Welcome message.")
    docs_url: str = Field(description="Path to the Swagger UI.")


class HealthResponse(BaseModel):
    api_status: Literal["ok"] = Field(description="API process status.")
    model_ready: bool = Field(description="Whether inference is available.")
    available_classes: int = Field(description="Number of model classes.")


class TopPredictionResponse(BaseModel):
    class_index: int = Field(description="Index in the model's class mapping.")
    label: str = Field(description="Class label for this output index.")
    score: float = Field(
        description="Uncalibrated softmax score; not a calibrated probability."
    )


class PredictionResponse(BaseModel):
    predicted_class: str | None = Field(
        description="Null until a validated decision threshold is available."
    )
    score_kind: Literal["uncalibrated_softmax"] = Field(
        description="Scores are uncalibrated softmax outputs."
    )
    abstained: bool = Field(
        description="True while the system is not authorized to confirm a diagnosis."
    )
    abstention_reason: str | None = Field(
        description="Reason the system abstained from confirming a diagnosis."
    )
    top_k: list[TopPredictionResponse] = Field(
        description="Top model candidates; these are not confirmed diagnoses."
    )


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    detail: ErrorDetail


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.predictor = None
    logger.info("Starting %s", APP_NAME)
    started = False
    try:
        try:
            predictor = DiseasePredictor()
        except (InferenceDependencyError, ModelArtifactError):
            logger.exception("Disease predictor could not be initialized")
        except Exception:
            logger.exception("Unexpected error during predictor initialization")
            raise
        else:
            app.state.predictor = predictor
            logger.info(
                "Disease predictor ready with %d classes",
                len(predictor.class_names),
            )
        started = True
        logger.info(
            "%s startup complete; model_ready=%s",
            APP_NAME,
            app.state.predictor is not None,
        )
        yield
    finally:
        app.state.predictor = None
        if started:
            logger.info("%s shutdown complete", APP_NAME)


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=LOCAL_FRONTEND_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _api_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={"code": code, "message": message},
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.exception("Unhandled backend error")
    return JSONResponse(
        status_code=500,
        content={
            "detail": {
                "code": "internal_server_error",
                "message": "An unexpected server error occurred.",
            }
        },
    )


@app.get(
    "/",
    response_model=WelcomeResponse,
    summary="API welcome",
    description="Returns the application name, version, welcome message, and Swagger URL.",
)
async def root() -> WelcomeResponse:
    return WelcomeResponse(
        name=APP_NAME,
        version=APP_VERSION,
        message="Welcome to the AGROVANTA farmer advisory API.",
        docs_url="/docs",
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Backend and model readiness",
    description=(
        "Reports whether the API is running and whether the prediction model "
        "is ready. Returns HTTP 503 when the model is unavailable."
    ),
    responses={
        503: {
            "model": HealthResponse,
            "description": "The API is running, but the model is unavailable.",
        }
    },
)
async def health(request: Request) -> HealthResponse | JSONResponse:
    predictor = getattr(request.app.state, "predictor", None)
    response = HealthResponse(
        api_status="ok",
        model_ready=predictor is not None,
        available_classes=(
            len(predictor.class_names) if predictor is not None else 0
        ),
    )
    if predictor is None:
        return JSONResponse(status_code=503, content=response.model_dump())
    return response


PREDICTION_ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Empty or invalid image upload."},
    413: {"model": ErrorResponse, "description": "Image or upload exceeds size limits."},
    415: {"model": ErrorResponse, "description": "Image format is not supported."},
    500: {"model": ErrorResponse, "description": "Prediction or model artifact failed."},
    503: {"model": ErrorResponse, "description": "Model or inference runtime is unavailable."},
}


@app.post(
    "/api/v1/predict",
    response_model=PredictionResponse,
    summary="Predict plant disease candidates",
    description=(
        "Accepts a JPEG, PNG, or BMP image as multipart form data. Returns the "
        "model's top-three uncalibrated softmax scores. The current system "
        "abstains from confirming a disease because no validated decision "
        "threshold exists; scores are not calibrated probabilities or diagnoses."
    ),
    responses=PREDICTION_ERROR_RESPONSES,
)
async def predict(
    request: Request,
    image: UploadFile = File(
        ...,
        description=(
            "Plant image file (JPEG, PNG, or BMP). Maximum upload size is 10 MiB."
        ),
    ),
) -> dict[str, object]:
    started_at = perf_counter()
    try:
        predictor = getattr(request.app.state, "predictor", None)
        if predictor is None:
            raise _api_error(
                503,
                "model_not_ready",
                "The disease prediction model is not ready.",
            )

        image_bytes = await image.read(MAX_UPLOAD_BYTES + 1)
        if not image_bytes:
            raise _api_error(400, "empty_upload", "The uploaded image is empty.")
        if len(image_bytes) > MAX_UPLOAD_BYTES:
            raise _api_error(
                413,
                "upload_too_large",
                "The uploaded image exceeds the 10 MiB limit.",
            )

        result = await run_in_threadpool(predictor.predict, image_bytes)
        logger.info(
            "Prediction request completed in %.1f ms",
            (perf_counter() - started_at) * 1000,
        )
        return result.to_dict()
    except HTTPException:
        raise
    except UnsupportedImageError as exc:
        raise _api_error(
            415,
            "unsupported_image",
            "Supported image formats are JPEG, PNG, and BMP.",
        ) from exc
    except ImageTooLargeError as exc:
        raise _api_error(
            413,
            "image_too_large",
            "The image exceeds the supported size limits.",
        ) from exc
    except InvalidImageError as exc:
        raise _api_error(
            400,
            "invalid_image",
            "The uploaded image is corrupt or unreadable.",
        ) from exc
    except InferenceDependencyError as exc:
        raise _api_error(
            503,
            "inference_dependency_unavailable",
            "The inference runtime is unavailable.",
        ) from exc
    except ModelArtifactError as exc:
        logger.exception("Inference model artifact failure")
        raise _api_error(
            500,
            "inference_failure",
            "The prediction could not be completed.",
        ) from exc
    finally:
        await image.close()