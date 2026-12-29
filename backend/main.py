from __future__ import annotations

import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter
from typing import AsyncIterator, Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from dotenv import load_dotenv
from pydantic import AliasChoices, BaseModel, Field, field_validator
from starlette.concurrency import run_in_threadpool

from backend.ai.agent import FarmerAssistant
from backend.ai.client import AIServiceError, GeminiTextClient
from backend.ai.schemas import FarmerAIResponse
from knowledge_base.kcc.retrieval import KCCRetriever
from ml.image_classifier.inference import (
    MAX_IMAGE_BYTES,
    DiseasePredictor,
    ImageTooLargeError,
    InferenceDependencyError,
    InvalidImageError,
    ModelArtifactError,
    UnsupportedImageError,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


APP_NAME = "AGROVANTA"
APP_VERSION = "0.1.0"
MAX_UPLOAD_BYTES = MAX_IMAGE_BYTES
DEFAULT_KCC_DATABASE = (
    Path(__file__).resolve().parents[1]
    / "knowledge_base"
    / "kcc"
    / "data"
    / "kcc.sqlite3"
)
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
    quality_warnings: list[str] = Field(default_factory=list)
    ood_suspected: bool = False
    max_score: float | None = None
    entropy: float | None = None
    inference_ms: float = Field(description="Image inference time in milliseconds.")


class EvaluationStatsResponse(BaseModel):
    model_name: str
    dataset: str
    split: str
    metrics: dict[str, float | int]
    limitations: str


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    detail: ErrorDetail


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1200)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=800)
    original_question: str | None = Field(default=None, max_length=800)
    answer_language: Literal["en", "bn", "hi", "te", "ta", "pa"] | None = Field(
        default=None,
        validation_alias=AliasChoices("answer_language", "language"),
    )
    query_language: str | None = Field(default=None, max_length=16)
    crop: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    season: str | None = Field(default=None, max_length=40)
    category: str | None = Field(default=None, max_length=100)
    query_type: str | None = Field(default=None, max_length=100)
    conversation_history: list[ChatMessage] = Field(default_factory=list, max_length=12)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Question must contain at least one non-space character.")
        return value


class KCCSourceResponse(BaseModel):
    organisation: str
    dataset_title: str
    dataset_url: str
    source_url: str
    attribution: str
    dataset_revision: str
    source_snapshot: str
    dataset_license: str
    original_source_license: str


class KCCCandidateResponse(BaseModel):
    id: str
    query: str
    answer: str | None
    query_lang: str | None
    answer_lang: str | None
    state: str | None
    district: str | None
    crop: str | None
    category: str | None
    query_type: str | None
    season: str | None
    year: int | None
    month: int | None
    dup_count: int | None
    retrieved_at: str
    source_dataset: str
    source_record_id: str
    source_year: int | None
    source_state: str | None
    source_district: str | None
    source_crop: str | None
    source_query_type: str | None
    query_language: str | None
    answer_language: str | None
    historical: bool
    verified: bool
    safety_flags: list[str]
    licence: str
    historical_unverified: bool
    safety_review_required: bool
    source: KCCSourceResponse


class AskResponse(BaseModel):
    abstained: bool
    abstention_reason: str | None
    candidates: list[KCCCandidateResponse]
    retrieval_method: str = "SQLite FTS5 BM25 with lexical-overlap abstention"
    notice: str = Field(
        default=(
            "KCC responses are historical records, not verified current advice. "
            "They are not generated or translated by AGROVANTA."
        )
    )


class ChatStatusResponse(BaseModel):
    assistant_configured: bool


class TranslationRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1600)
    source_language: Literal["en", "bn", "hi", "te", "ta", "pa"] | None = None
    target_language: Literal["en", "bn", "hi", "te", "ta", "pa"]

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must contain at least one non-space character.")
        return value


class TranslationResponse(BaseModel):
    translated_text: str
    target_language: Literal["en", "bn", "hi", "te", "ta", "pa"]
    machine_translated: Literal[True] = True


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.predictor = None
    app.state.ai_client = None
    app.state.farmer_assistant = None
    kcc_retriever = KCCRetriever(
        Path(os.getenv("AGROVANTA_KCC_DATABASE", str(DEFAULT_KCC_DATABASE))),
        enabled=os.getenv("AGROVANTA_KCC_NONCOMMERCIAL_ONLY", "").casefold()
        == "true",
    )
    app.state.kcc_retriever = kcc_retriever
    logger.info("Starting %s", APP_NAME)
    started = False
    try:
        if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL"):
            ai_client = None
            try:
                ai_client = GeminiTextClient()
                farmer_assistant = FarmerAssistant(
                    client=ai_client,
                    retriever=kcc_retriever,
                )
            except Exception:
                logger.exception("AI chat service could not be initialized")
                if ai_client is not None:
                    try:
                        await ai_client.close()
                    except Exception:
                        logger.exception("AI client cleanup after startup failure failed")
            else:
                app.state.ai_client = ai_client
                app.state.farmer_assistant = farmer_assistant
                logger.info("AI chat service initialized")
        else:
            logger.info("AI chat service unavailable: Gemini configuration is incomplete")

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
        ai_client = getattr(app.state, "ai_client", None)
        try:
            if ai_client is not None:
                await ai_client.close()
        except Exception:
            logger.exception("AI client shutdown failed")
        finally:
            app.state.farmer_assistant = None
            app.state.ai_client = None
            app.state.predictor = None
            app.state.kcc_retriever = None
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
        return {**result.to_dict(), "inference_ms": round((perf_counter() - started_at) * 1000, 2)}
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


@app.get("/api/v1/inference/stats", response_model=EvaluationStatsResponse,
         summary="Held-out classifier evaluation statistics")
async def inference_stats() -> EvaluationStatsResponse:
    metrics_path = PROJECT_ROOT / "experiments" / "evaluation" / "test_metrics.json"
    try:
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise _api_error(503, "evaluation_stats_unavailable", "Saved evaluation statistics are unavailable.") from exc
    return EvaluationStatsResponse(
        model_name="Fine-tuned MobileNetV2",
        dataset="PlantVillage",
        split="held-out test split",
        metrics=metrics,
        limitations="Offline held-out dataset evaluation; not a measure of field performance. Softmax scores are uncalibrated.",
    )


@app.post(
    "/api/v1/ask",
    response_model=AskResponse,
    summary="Retrieve historical KCC answer candidates",
    description=(
        "Searches an explicitly enabled local KCC-Pairs lexical index. It does "
        "not generate or translate answers. Results are historical, unverified "
        "records; low-overlap and safety-sensitive requests abstain."
    ),
)
async def ask_agrovanta(
    request: Request,
    payload: AskRequest,
) -> AskResponse:
    retriever: KCCRetriever | None = getattr(
        request.app.state,
        "kcc_retriever",
        None,
    )
    if retriever is None:
        raise _api_error(
            503,
            "retrieval_unavailable",
            "The agricultural retrieval service is not ready.",
        )

    result = await run_in_threadpool(
        retriever.search,
        payload.question.strip(),
        answer_language=payload.answer_language,
        query_language=payload.query_language,
        crop=payload.crop,
        state=payload.state,
        district=payload.district,
        season=payload.season,
        category=payload.category,
        query_type=payload.query_type,
    )
    return AskResponse(
        abstained=result.abstained,
        abstention_reason=result.abstention_reason,
        candidates=result.candidates,
    )


@app.get(
    "/api/v1/chat/status",
    response_model=ChatStatusResponse,
    summary="Check assistant configuration",
)
async def chat_status(request: Request) -> ChatStatusResponse:
    return ChatStatusResponse(
        assistant_configured=getattr(
            request.app.state,
            "farmer_assistant",
            None,
        ) is not None
    )


@app.post(
    "/api/v1/crop-doctor/analyze",
    summary="Analyze an attached plant image for Crop Doctor",
)
async def crop_doctor_analyze(
    request: Request,
    image: UploadFile | None = File(
        default=None,
        description="Optional plant image JPEG, PNG or BMP.",
    ),
    question: str = Form(default="", max_length=800),
    answer_language: Literal["en", "bn", "hi", "te", "ta", "pa"] = Form(
        default="en"
    ),
    candidate_labels: str = Form(default="", max_length=2000),
    field_context: str = Form(default="", max_length=2000),
) -> dict[str, object]:
    client: GeminiTextClient | None = getattr(request.app.state, "ai_client", None)
    if client is None:
        raise _api_error(
            503,
            "vision_service_unavailable",
            "The multimodal plant assistance service is not configured or available.",
        )

    image_bytes: bytes | None = None
    mime_type = "image/jpeg"
    if image is not None:
        image_bytes = await image.read(MAX_UPLOAD_BYTES + 1)
        if len(image_bytes) > MAX_UPLOAD_BYTES:
            raise _api_error(
                413,
                "upload_too_large",
                "The uploaded image exceeds the 10 MiB limit.",
            )
        mime_type = image.content_type or "image/jpeg"
        if mime_type not in {"image/jpeg", "image/png", "image/bmp"}:
            raise _api_error(
                415,
                "unsupported_image",
                "Supported image formats are JPEG, PNG, and BMP.",
            )

    language_names = {
        "en": "English",
        "bn": "Bengali",
        "hi": "Hindi",
        "te": "Telugu",
        "ta": "Tamil",
        "pa": "Punjabi",
    }
    instructions = (
        "You are AGROVANTA Crop Doctor, an agricultural image and question assistant "
        f"for Indian farmers. Respond in {language_names[answer_language]}, using clear "
        "headings and practical, non-alarmist language. "
        "The 38-class plant classifier supplies uncalibrated candidate labels from PlantVillage, "
        "not a confirmed diagnosis or full coverage of all crops, field diseases, or unknown lesions. "
        "If candidate labels look unrelated to the described symptoms or image clarity is uncertain, "
        "explicitly state that the disease is unconfirmed and list possible alternatives. "
        "Distinguish: (1) likely visual observations, (2) possible crop or disease causes and alternatives, "
        "(3) prevention and field checks, and (4) next steps with a local KVK or agricultural expert. "
        "Do not claim a 90%+ diagnosis or cite ICAR/KVK verification unless a real source is provided. "
        "Do not invent pesticide, fungicide, or fertilizer doses; direct the farmer to product labels and local KVK guidance."
    )
    user_input = (
        f"FARMER QUESTION:\n{question.strip() or 'Please inspect this plant image.'}\n\n"
        f"38-CLASS MODEL CANDIDATES:\n{candidate_labels or 'No candidate labels supplied.'}\n\n"
        f"FARMER FIELD CONTEXT:\n{field_context or 'Not supplied.'}"
    )

    try:
        if image is not None:
            answer = await client.generate_image_response(
                instructions=instructions,
                user_input=user_input,
                image_bytes=image_bytes or b"",
                mime_type=mime_type,
                max_output_tokens=2200,
            )
        else:
            answer = await client.generate_text(
                instructions=instructions,
                user_input=user_input,
                max_output_tokens=2200,
            )
    except AIServiceError as exc:
        logger.warning("Crop Doctor vision generation failed: %s", type(exc).__name__)
        raise _api_error(
            503,
            "crop_doctor_unavailable",
            "The multimodal response service is temporarily unavailable.",
        ) from exc
    finally:
        if image is not None:
            await image.close()

    return {
        "answer": answer,
        "answer_language": answer_language,
        "historical": False,
        "verified": False,
        "diagnosis_confirmed": False,
        "machine_generated": True,
    }


@app.post(
    "/api/v1/translate",
    response_model=TranslationResponse,
    summary="Translate a farmer's draft message",
)
async def translate_agrovanta(
    request: Request,
    payload: TranslationRequest,
) -> TranslationResponse:
    client: GeminiTextClient | None = getattr(request.app.state, "ai_client", None)
    if client is None:
        raise _api_error(
            503,
            "translation_unavailable",
            "The translation service is not configured or available.",
        )

    language_names = {
        "en": "English",
        "bn": "Bengali",
        "hi": "Hindi",
        "te": "Telugu",
        "ta": "Tamil",
        "pa": "Punjabi",
    }
    target_language = language_names[payload.target_language]
    source_language = (
        language_names[payload.source_language]
        if payload.source_language
        else None
    )
    try:
        translated_text = await client.generate_text(
            instructions=(
                (
                    f"Translate the user's text faithfully from {source_language} "
                    f"into {target_language}. "
                    if source_language
                    else f"Detect the source language and translate the user's text faithfully into {target_language}. "
                ) + "Return only the translation, without answering or explaining. "
                "Preserve the meaning, crop and place names, numbers, units, "
                "and uncertainty. Do not add or remove agricultural instructions."
            ),
            user_input=payload.text.strip(),
            max_output_tokens=1200,
        )
    except AIServiceError as exc:
        logger.warning("Draft translation service failed: %s", type(exc).__name__)
        raise _api_error(
            503,
            "translation_unavailable",
            "Translation is temporarily unavailable. Your original text is unchanged.",
        ) from exc

    return TranslationResponse(
        translated_text=translated_text,
        target_language=payload.target_language,
    )


@app.post(
    "/api/v1/chat",
    response_model=FarmerAIResponse,
    summary="Chat with the AI-assisted farmer assistant",
    description=(
        "Provides a separate AI-assisted response using the configured text "
        "service and conservative historical KCC evidence handling."
    ),
    responses={
        503: {
            "model": ErrorResponse,
            "description": "The AI chat service is not configured or available.",
        },
        500: {
            "model": ErrorResponse,
            "description": "The chat response could not be completed.",
        },
    },
)
async def chat_agrovanta(
    request: Request,
    payload: AskRequest,
) -> FarmerAIResponse:
    assistant: FarmerAssistant | None = getattr(
        request.app.state,
        "farmer_assistant",
        None,
    )
    if assistant is None:
        raise _api_error(
            503,
            "ai_service_unavailable",
            "The AI chat service is not configured or available.",
        )

    try:
        response = await assistant.answer(
            payload.question.strip(),
            original_question=payload.original_question,
            answer_language=payload.answer_language,
            query_language=payload.query_language,
            crop=payload.crop,
            state=payload.state,
            district=payload.district,
            season=payload.season,
            category=payload.category,
            query_type=payload.query_type,
            conversation_history=[
                message.model_dump() for message in payload.conversation_history
            ],
        )
        return FarmerAIResponse.model_validate(response)
    except Exception as exc:
        logger.exception("Unexpected AI chat request failure")
        raise _api_error(
            500,
            "ai_chat_failed",
            "The AI chat request could not be completed.",
        ) from exc


@app.post(
    "/api/v1/chat/stream",
    summary="Stream an AGROVANTA chat response",
    response_class=StreamingResponse,
)
async def chat_agrovanta_stream(
    request: Request,
    payload: AskRequest,
) -> StreamingResponse:
    assistant: FarmerAssistant | None = getattr(
        request.app.state,
        "farmer_assistant",
        None,
    )
    if assistant is None:
        raise _api_error(
            503,
            "ai_service_unavailable",
            "The chat service is not configured or available.",
        )

    async def event_stream() -> AsyncIterator[str]:
        events: asyncio.Queue[tuple[str, object] | None] = asyncio.Queue()

        async def publish_token(token: str) -> None:
            await events.put(("token", {"text": token}))

        async def generate() -> None:
            try:
                response = await assistant.answer(
                    payload.question.strip(),
                    original_question=payload.original_question,
                    answer_language=payload.answer_language,
                    query_language=payload.query_language,
                    crop=payload.crop,
                    state=payload.state,
                    district=payload.district,
                    season=payload.season,
                    category=payload.category,
                    query_type=payload.query_type,
                    conversation_history=[
                        message.model_dump() for message in payload.conversation_history
                    ],
                    on_token=publish_token,
                )
                await events.put(("complete", response.model_dump(mode="json")))
            except Exception:
                logger.exception("Unexpected streamed chat request failure")
                await events.put((
                    "error",
                    {"message": "AGROVANTA could not complete this response. Please try again."},
                ))
            finally:
                await events.put(None)

        task = asyncio.create_task(generate())
        try:
            while True:
                item = await events.get()
                if item is None:
                    break
                event_name, data = item
                yield f"event: {event_name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )
