from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Sequence
from typing import Any

from google import genai
from google.genai import errors, types


logger = logging.getLogger(__name__)


class AIConfigurationError(Exception):
    """Raised when the AI client configuration is incomplete."""


class AIServiceError(Exception):
    """Base class for safe, categorized generation failures."""


class AIAuthenticationError(AIServiceError):
    """Raised when the configured service credentials are rejected."""


class AIQuotaError(AIServiceError):
    """Raised when a generation request exceeds the available quota."""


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
    """Asynchronous Gemini text-generation client for AGROVANTA."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float = 180.0,
        client: genai.Client | None = None,
    ) -> None:
        import os

        resolved_api_key = api_key or os.getenv("GEMINI_API_KEY")
        resolved_model = model or os.getenv("GEMINI_MODEL")

        if not resolved_api_key:
            raise AIConfigurationError("GEMINI_API_KEY is not configured.")
        if not resolved_model:
            raise AIConfigurationError("GEMINI_MODEL is not configured.")

        self.model = resolved_model
        self.timeout = timeout
        self._client = client or genai.Client(
            api_key=resolved_api_key,
            http_options=types.HttpOptions(timeout=max(1, int(timeout * 1000))),
        )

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
            text = message.get("content", "").strip()
            if text:
                contents.append(types.Content(role=role, parts=[types.Part(text=text)]))
        contents.append(types.Content(role="user", parts=[types.Part(text=user_input)]))
        return contents

    @staticmethod
    def _config(instructions: str, max_output_tokens: int) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            system_instruction=instructions,
            temperature=0.8,
            candidate_count=1,
            max_output_tokens=max_output_tokens,
        )

    async def generate_text(
        self,
        *,
        instructions: str,
        user_input: str,
        max_output_tokens: int = 1800,
        conversation_history: Sequence[dict[str, str]] | None = None,
    ) -> str:
        """Generate one complete response using the async SDK."""
        try:
            response = await asyncio.wait_for(
                self._client.aio.models.generate_content(
                    model=self.model,
                    contents=self._contents(user_input, conversation_history),
                    config=self._config(instructions, max_output_tokens),
                ),
                timeout=self.timeout,
            )
            reason = _check_response_finish(response)
            logger.info("Text generation completed (finish_reason=%s)", reason or "unspecified")
            answer = (getattr(response, "text", None) or "").strip()
            if not answer:
                logger.info("Text generation returned no text (finish_reason=%s)", reason)
                raise EmptyAIResponseError("The generation service returned no text.")
            return answer
        except (AIServiceError, AIConfigurationError):
            raise
        except Exception as exc:
            _raise_service_error(exc)

    async def generate_image_response(
        self,
        *,
        instructions: str,
        user_input: str,
        image_bytes: bytes,
        mime_type: str,
        max_output_tokens: int = 1800,
    ) -> str:
        """Generate a multimodal response from a farmer image and text."""
        try:
            parts = [
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                types.Part(text=user_input),
            ]
            response = await asyncio.wait_for(
                self._client.aio.models.generate_content(
                    model=self.model,
                    contents=[types.Content(role="user", parts=parts)],
                    config=self._config(instructions, max_output_tokens),
                ),
                timeout=self.timeout,
            )
            reason = _check_response_finish(response)
            answer = (getattr(response, "text", None) or "").strip()
            if not answer:
                raise EmptyAIResponseError("The vision response returned no text.")
            logger.info("Vision generation completed (finish_reason=%s)", reason or "unspecified")
            return answer
        except (AIServiceError, AIConfigurationError):
            raise
        except Exception as exc:
            _raise_service_error(exc)

    async def generate_text_stream(
        self,
        *,
        instructions: str,
        user_input: str,
        max_output_tokens: int = 1800,
        conversation_history: Sequence[dict[str, str]] | None = None,
    ) -> AsyncIterator[str]:
        """Yield text as it arrives from Gemini's native async stream."""
        accumulated = False
        try:
            last_reason = None
            async with asyncio.timeout(self.timeout):
                stream = await self._client.aio.models.generate_content_stream(
                    model=self.model,
                    contents=self._contents(user_input, conversation_history),
                    config=self._config(instructions, max_output_tokens),
                )
                async for chunk in stream:
                    last_reason = _check_response_finish(chunk) or last_reason
                    text = (getattr(chunk, "text", None) or "")
                    if text:
                        accumulated = True
                        yield text
            logger.info(
                "Streaming text generation completed (finish_reason=%s)",
                last_reason or "unspecified",
            )
            if not accumulated:
                raise EmptyAIResponseError("The generation service returned no text.")
        except (AIServiceError, AIConfigurationError):
            raise
        except Exception as exc:
            _raise_service_error(exc)

    async def close(self) -> None:
        """Close the asynchronous API client."""
        await self._client.aio.aclose()


# Temporary compatibility alias for existing AGROVANTA imports.
OpenAITextClient = GeminiTextClient
