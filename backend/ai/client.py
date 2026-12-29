from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import AsyncIterator, Sequence
from typing import Any

from google import genai
from google.genai import errors, types


logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 45.0
DEFAULT_TEMPERATURE = 0.45
DEFAULT_MAX_OUTPUT_TOKENS = 1800


class AIConfigurationError(Exception):
    """Raised when the AI client configuration is incomplete."""


class AIServiceError(Exception):
    """Base class for safe, categorized generation failures."""


class AIAuthenticationError(AIServiceError):
    """Raised when the configured service credentials are rejected."""


class AIQuotaError(AIServiceError):
    """Raised when a generation request exceeds the available quota."""


class ServiceUnavailableError(AIServiceError):
    """Raised when the provider model is temporarily overloaded or unavailable."""


class AITimeoutError(AIServiceError):
    """Raised when generation times out or cannot reach the service."""


class EmptyAIResponseError(AIServiceError):
    """Raised when the model returns no usable text."""


class IncompleteAIResponseError(AIServiceError):
    """Raised when generation stops at its output-token limit."""


class SafetyBlockedAIResponseError(AIServiceError):
    """Raised when the provider blocks a response for safety reasons."""


class ContentFilteredAIResponseError(AIServiceError):
    """Raised when a provider content or provenance filter blocks a response."""


def _finish_reason(response: Any) -> str | None:
    candidates = getattr(response, "candidates", None) or []
    if not candidates:
        return None
    reason = getattr(candidates[0], "finish_reason", None)
    return getattr(reason, "name", None) or getattr(reason, "value", None) or (
        str(reason) if reason is not None else None
    )


def _check_response_finish(response: Any) -> str | None:
    reason = _finish_reason(response)
    if reason in {"MAX_TOKENS", "FinishReason.MAX_TOKENS"}:
        raise IncompleteAIResponseError("Generation reached the output-token limit.")
    if reason in {
        "SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "MODEL_ARMOR",
        "FinishReason.SAFETY", "FinishReason.BLOCKLIST",
        "FinishReason.PROHIBITED_CONTENT", "FinishReason.SPII",
        "FinishReason.MODEL_ARMOR",
    }:
        raise SafetyBlockedAIResponseError("The provider blocked this response.")
    if reason in {"RECITATION", "IMAGE_RECITATION", "FinishReason.RECITATION"}:
        raise ContentFilteredAIResponseError("The provider's content filter blocked this response.")
    prompt_feedback = getattr(response, "prompt_feedback", None)
    block_reason = getattr(prompt_feedback, "block_reason", None)
    block_value = getattr(block_reason, "name", None) or getattr(block_reason, "value", None)
    if block_value and str(block_value) not in {"0", "BLOCK_REASON_UNSPECIFIED", "UNSPECIFIED"}:
        raise SafetyBlockedAIResponseError("The provider blocked this prompt.")
    return reason


def _raise_service_error(exc: Exception) -> None:
    if isinstance(exc, errors.APIError):
        status = getattr(exc, "code", None)
        error_data = getattr(exc, "response_json", None)
        provider_status = (
            error_data.get("error", {}).get("status")
            if isinstance(error_data, dict)
            and isinstance(error_data.get("error"), dict)
            else None
        )
        logger.warning("Text generation API failure (status=%s)", status)
        if status == 429 or provider_status == "RESOURCE_EXHAUSTED":
            raise AIQuotaError("The generation service quota is unavailable.") from exc
        if status == 503 or provider_status == "UNAVAILABLE":
            raise ServiceUnavailableError(
                "The generation service is temporarily experiencing high demand. Please try again shortly."
            ) from exc
        if status in {401, 403} or provider_status in {"UNAUTHENTICATED", "PERMISSION_DENIED"}:
            raise AIAuthenticationError("The generation service rejected its credentials.") from exc
        if status in {408, 504}:
            raise AITimeoutError("The generation service timed out.") from exc
        raise AIServiceError("The generation service returned an API error.") from exc

    class_name = type(exc).__name__.casefold()
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)) or any(
        term in class_name for term in ("timeout", "connecterror", "networkerror")
    ):
        logger.warning("Text generation network or timeout failure (%s)", type(exc).__name__)
        raise AITimeoutError("The generation service could not be reached in time.") from exc

    logger.exception("Unexpected text generation failure (%s)", type(exc).__name__)
    raise AIServiceError("Text generation failed.") from exc


class GeminiTextClient:
    """Asynchronous Gemini text-generation client with model-fallback support."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        fallback_models: Sequence[str] | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        client: genai.Client | None = None,
    ) -> None:
        resolved_api_key = api_key or os.getenv("GEMINI_API_KEY")
        resolved_model = model or os.getenv("GEMINI_MODEL")

        if not resolved_api_key:
            raise AIConfigurationError("GEMINI_API_KEY is not configured.")
        if not resolved_model:
            raise AIConfigurationError("GEMINI_MODEL is not configured.")

        raw_fallbacks = (
            list(fallback_models)
            if fallback_models is not None
            else [
                m.strip()
                for m in (os.getenv("GEMINI_FALLBACK_MODELS") or "").split(",")
                if m.strip()
            ]
        )
        self.model = resolved_model
        self.fallback_models = [m for m in raw_fallbacks if m != resolved_model]
        self.timeout = max(1.0, float(timeout))
        self._client = client or genai.Client(
            api_key=resolved_api_key,
            http_options=types.HttpOptions(timeout=int(self.timeout * 1000)),
        )

    def _candidate_models(self) -> list[str]:
        return [self.model, *self.fallback_models]

    @staticmethod
    def _contents(
        user_input: str,
        conversation_history: Sequence[dict[str, str]] | None,
    ) -> str | list[types.Content]:
        if not conversation_history:
            return user_input
        contents: list[types.Content] = []
        for message in conversation_history[-12:]:
            role = "model" if message.get("role") == "assistant" else "user"
            text = (message.get("content") or "").strip()
            if text:
                contents.append(types.Content(role=role, parts=[types.Part(text=text)]))
        contents.append(types.Content(role="user", parts=[types.Part(text=user_input)]))
        return contents

    @staticmethod
    def _config(instructions: str, max_output_tokens: int) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            system_instruction=instructions,
            temperature=DEFAULT_TEMPERATURE,
            candidate_count=1,
            max_output_tokens=max_output_tokens,
        )

    async def generate_text(
        self,
        *,
        instructions: str,
        user_input: str,
        max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
        conversation_history: Sequence[dict[str, str]] | None = None,
    ) -> str:
        """Generate one complete response using the async SDK with optional fallback models."""
        contents = self._contents(user_input, conversation_history)
        config = self._config(instructions, max_output_tokens)
        models = self._candidate_models()

        for idx, model_name in enumerate(models):
            try:
                response = await asyncio.wait_for(
                    self._client.aio.models.generate_content(
                        model=model_name,
                        contents=contents,
                        config=config,
                    ),
                    timeout=self.timeout,
                )
                reason = _check_response_finish(response)
                logger.info(
                    "Text generation completed (model=%s, finish_reason=%s)",
                    model_name,
                    reason or "unspecified",
                )
                answer = (getattr(response, "text", None) or "").strip()
                if not answer:
                    logger.info(
                        "Text generation returned no text (model=%s, finish_reason=%s)",
                        model_name,
                        reason,
                    )
                    raise EmptyAIResponseError("The generation service returned no text.")
                return answer
            except (AIServiceError, AIConfigurationError) as exc:
                is_transient = isinstance(exc, (ServiceUnavailableError, AIQuotaError, AITimeoutError))
                if is_transient and idx + 1 < len(models):
                    logger.warning(
                        "Model %s hit %s; trying fallback model %s",
                        model_name,
                        type(exc).__name__,
                        models[idx + 1],
                    )
                    continue
                raise
            except Exception as exc:
                try:
                    _raise_service_error(exc)
                except (ServiceUnavailableError, AIQuotaError, AITimeoutError) as mapped:
                    if idx + 1 < len(models):
                        logger.warning(
                            "Model %s hit %s; trying fallback model %s",
                            model_name,
                            type(mapped).__name__,
                            models[idx + 1],
                        )
                        continue
                    raise mapped from exc

        raise ServiceUnavailableError("All configured models are temporarily unavailable.")

    async def generate_image_response(
        self,
        *,
        instructions: str,
        user_input: str,
        image_bytes: bytes,
        mime_type: str,
        max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
    ) -> str:
        """Generate a multimodal response from a farmer image and text."""
        parts = [
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            types.Part(text=user_input),
        ]
        contents = [types.Content(role="user", parts=parts)]
        config = self._config(instructions, max_output_tokens)
        models = self._candidate_models()

        for idx, model_name in enumerate(models):
            try:
                response = await asyncio.wait_for(
                    self._client.aio.models.generate_content(
                        model=model_name,
                        contents=contents,
                        config=config,
                    ),
                    timeout=self.timeout,
                )
                reason = _check_response_finish(response)
                answer = (getattr(response, "text", None) or "").strip()
                if not answer:
                    raise EmptyAIResponseError("The vision response returned no text.")
                logger.info(
                    "Vision generation completed (model=%s, finish_reason=%s)",
                    model_name,
                    reason or "unspecified",
                )
                return answer
            except (AIServiceError, AIConfigurationError) as exc:
                is_transient = isinstance(exc, (ServiceUnavailableError, AIQuotaError, AITimeoutError))
                if is_transient and idx + 1 < len(models):
                    continue
                raise
            except Exception as exc:
                try:
                    _raise_service_error(exc)
                except (ServiceUnavailableError, AIQuotaError, AITimeoutError) as mapped:
                    if idx + 1 < len(models):
                        continue
                    raise mapped from exc

        raise ServiceUnavailableError("All configured vision models are temporarily unavailable.")

    async def generate_text_stream(
        self,
        *,
        instructions: str,
        user_input: str,
        max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
        conversation_history: Sequence[dict[str, str]] | None = None,
    ) -> AsyncIterator[str]:
        """Yield text progressively from Gemini's async stream with fallback support."""
        contents = self._contents(user_input, conversation_history)
        config = self._config(instructions, max_output_tokens)
        models = self._candidate_models()

        for idx, model_name in enumerate(models):
            accumulated = False
            try:
                last_reason = None
                async with asyncio.timeout(self.timeout):
                    stream = await self._client.aio.models.generate_content_stream(
                        model=model_name,
                        contents=contents,
                        config=config,
                    )
                    async for chunk in stream:
                        last_reason = _check_response_finish(chunk) or last_reason
                        text = getattr(chunk, "text", None) or ""
                        if text:
                            accumulated = True
                            yield text
                logger.info(
                    "Streaming text generation completed (model=%s, finish_reason=%s)",
                    model_name,
                    last_reason or "unspecified",
                )
                if not accumulated:
                    raise EmptyAIResponseError("The generation service returned no text.")
                return
            except (AIServiceError, AIConfigurationError) as exc:
                is_transient = isinstance(exc, (ServiceUnavailableError, AIQuotaError, AITimeoutError))
                if not accumulated and is_transient and idx + 1 < len(models):
                    logger.warning(
                        "Stream on %s failed before tokens with %s; trying %s",
                        model_name,
                        type(exc).__name__,
                        models[idx + 1],
                    )
                    continue
                raise
            except Exception as exc:
                try:
                    _raise_service_error(exc)
                except (ServiceUnavailableError, AIQuotaError, AITimeoutError) as mapped:
                    if not accumulated and idx + 1 < len(models):
                        logger.warning(
                            "Stream on %s failed before tokens with %s; trying %s",
                            model_name,
                            type(mapped).__name__,
                            models[idx + 1],
                        )
                        continue
                    raise mapped from exc

    async def close(self) -> None:
        """Close the asynchronous API client."""
        await self._client.aio.aclose()


# Temporary compatibility alias for existing AGROVANTA imports.
OpenAITextClient = GeminiTextClient