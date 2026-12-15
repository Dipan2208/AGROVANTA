
from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from backend.ai.client import (
    AIAuthenticationError,
    AIQuotaError,
    AITimeoutError,
    ContentFilteredAIResponseError,
    EmptyAIResponseError,
    IncompleteAIResponseError,
    OpenAITextClient,
    SafetyBlockedAIResponseError,
)
from backend.ai.prompts import (
    SUPPORTED_LANGUAGES,
    build_farmer_instructions,
)
from backend.ai.safety import check_agricultural_question
from backend.ai.schemas import (
    FarmerAIResponse,
    HistoricalKCCReference,
)


logger = logging.getLogger(__name__)


class Retriever(Protocol):
    def search(self, question: str, **kwargs: Any) -> Any:
        ...


# These patterns are intentionally conservative and English-focused.
# They are preliminary routing rules, not a complete safety classifier.
ACTIONABLE_PATTERNS = (
    r"\b(?:how|when|where)\b.{0,35}\b(?:treat|treatment|cure|spray|apply|application|dosage|dose|remedy)\b",
    r"\b(?:should|can|could)\s+i\b.{0,35}\b(?:treat|cure|spray|apply|dose|use)\b",
    r"\b(?:give|tell) me\b.{0,30}\b(?:dosage|dose|remedy|treatment)\b",
    r"\b(?:control|manage)\b.{0,45}\b(?:pests?|diseases?|infection|weeds?)\b",
    r"\b(?:recommend|recommendation)\b",
    r"\bwhat should i do\b",
    r"\bhow can i manage\b|\bhow to manage\b",
    r"\b(?:what|which)\s+(?:pesticide|insecticide|herbicide|fungicide|chemical|fertili[sz]er)\b.{0,50}\b(?:should|can|could|use|apply|spray)\b",
    r"\b(?:pesticide|insecticide|herbicide|fungicide)\b.{0,35}\b(?:use|apply|spray|dosage|dose)\b",
    r"\b(?:how|when|where)\b.{0,40}\b(?:plant|sow|fertili[sz]e|irrigate|prune|harvest)\b",
)

EDUCATIONAL_STARTS = (
    "what is ",
    "what are ",
    "define ",
    "explain ",
    "meaning of ",
    "why does ",
    "why do ",
    "how does ",
    "how do ",
    "difference between ",
    "how can i improve ",
    "how do i improve ",
    "can you explain ",
    "could you explain ",
    "tell me about ",
    "when is ",
    "when do ",
    "when are ",
    "why is ",
    "why are ",
    "what happens when ",
)

FOLLOW_UP_CUES = (
    "explain more", "tell me more", "give an example", "give me an example",
    "provide an example", "what about ", "how does that ", "how do they ",
    "why is that ", "what does that ", "can you expand", "elaborate",
)

LOCAL_CONTEXT_CUES = (
    "in my area", "in my region", "in my state", "in my district",
    "for my location", "near me", "locally", "local recommendation",
    "for my farm", "on my farm", "in my field", "here in",
)
SEASON_CONTEXT_CUES = (
    "when should", "when to", "sowing time", "planting time",
    "harvest time", "which season", "what season",
)
CONTEXT_QUESTIONS = {
    "crop": "Which crop should I use for context?",
    "state": "Which state are you asking about?",
    "season": "Which season or month should I consider?",
}


def is_actionable_question(question: str) -> bool:
    normalized = " ".join(question.casefold().split())
    return any(re.search(pattern, normalized) for pattern in ACTIONABLE_PATTERNS)


def is_general_educational_question(question: str) -> bool:
    normalized = " ".join(question.casefold().split())

    if is_actionable_question(normalized):
        return False

    return normalized.startswith(EDUCATIONAL_STARTS)


def is_contextual_follow_up(
    question: str,
    conversation_history: list[dict[str, str]],
) -> bool:
    normalized = " ".join(question.casefold().split())
    return bool(conversation_history) and any(
        cue in normalized for cue in FOLLOW_UP_CUES
    )


def _primary_question(
    question: str,
    conversation_history: list[dict[str, str]],
    original_question: str | None,
) -> str:
    if original_question and original_question.strip():
        return original_question.strip()
    if is_contextual_follow_up(question, conversation_history):
        return next(
            (
                message["content"].strip()
                for message in conversation_history
                if message.get("role") == "user" and message.get("content", "").strip()
            ),
            question.strip(),
        )
    return question.strip()


def _next_missing_context(
    question: str,
    *,
    crop: str | None,
    state: str | None,
    district: str | None,
    season: str | None,
) -> str | None:
    normalized = " ".join(question.casefold().split())
    if not any(cue in normalized for cue in LOCAL_CONTEXT_CUES + SEASON_CONTEXT_CUES):
        return None

    needs_crop = any(
        phrase in normalized
        for phrase in ("my crop", "this crop", "my farm", "my field", "my plant")
    ) or any(cue in normalized for cue in SEASON_CONTEXT_CUES)
    needs_season = any(cue in normalized for cue in SEASON_CONTEXT_CUES)

    if needs_crop and not crop:
        return "crop"
    if not state and not district:
        return "state"
    if needs_season and not season:
        return "season"
    return None


def _historical_references(
    candidates: list[dict[str, Any]],
) -> list[HistoricalKCCReference]:
    return [
        HistoricalKCCReference(
            record_id=str(candidate["id"]),
            original_question=str(candidate["query"]),
            answer_available=bool(candidate.get("answer")),
            historical=True,
            verified=False,
        )
        for candidate in candidates
    ]


class FarmerAssistant:
    """Conservative orchestration for AGROVANTA's farmer assistant."""

    def __init__(
        self,
        *,
        client: OpenAITextClient,
        retriever: Retriever,
    ) -> None:
        self.client = client
        self.retriever = retriever

    async def answer(
        self,
        question: str,
        *,
        answer_language: str = "en",
        query_language: str | None = None,
        crop: str | None = None,
        state: str | None = None,
        district: str | None = None,
        season: str | None = None,
        category: str | None = None,
        query_type: str | None = None,
        conversation_history: list[dict[str, str]] | None = None,
        original_question: str | None = None,
        on_token: Callable[[str], Awaitable[None]] | None = None,
    ) -> FarmerAIResponse:

        history = conversation_history or []
        primary_question = _primary_question(question, history, original_question)

        language = (
            answer_language
            if answer_language in SUPPORTED_LANGUAGES
            else "en"
        )

        safety = check_agricultural_question(question)
        primary_safety = check_agricultural_question(primary_question)

        if not safety.allowed or not primary_safety.allowed:
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                safety_notice=(
                    "This question may require safety-sensitive "
                    "agricultural guidance. AGROVANTA cannot provide "
                    "an unverified recommendation. Please consult a "
                    "qualified agricultural extension officer or KVK."
                ),
            )

        # Historical records cannot validate current farm interventions.
        if is_actionable_question(primary_question) or is_actionable_question(question):
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                safety_notice=(
                    "This question requests an agricultural intervention. "
                    "Historical records and added farm context cannot establish "
                    "a safe current recommendation. Please consult a qualified "
                    "agricultural extension officer or KVK."
                ),
            )

        next_context_field = _next_missing_context(
            primary_question,
            crop=crop,
            state=state,
            district=district,
            season=season,
        )
        if next_context_field:
            return FarmerAIResponse(
                answer=None,
                answer_source="clarification",
                answer_language=language,
                safety_notice=(
                    "I’ll collect the missing context one detail at a time. "
                    "Having these details does not guarantee that verified "
                    "local evidence is available for a recommendation."
                ),
                follow_up_questions=[CONTEXT_QUESTIONS[next_context_field]],
                next_context_field=next_context_field,
            )

        contextual_follow_up = is_contextual_follow_up(question, history)

        try:
            retrieval = await asyncio.to_thread(
                self.retriever.search,
                primary_question,
                answer_language=language,
                query_language=query_language,
                crop=crop,
                state=state,
                district=district,
                season=season,
                category=category,
                query_type=query_type,
            )
        except Exception:
            logger.exception("KCC retrieval failed during AI orchestration")
            # Historical retrieval supplements general educational answers;
            # its outage must not block a safe science explanation.
            retrieval = None

        candidates = getattr(retrieval, "candidates", []) if retrieval else []

        # Never expose safety-flagged answers to the language model.
        safe_candidates = [
            candidate
            for candidate in candidates
            if not candidate.get("safety_review_required", True)
            and candidate.get("answer")
            and candidate.get("historical") is True
            and candidate.get("verified") is False
        ]

        references = _historical_references(safe_candidates)

        use_historical_evidence = bool(safe_candidates)

        if (
            not use_historical_evidence
            and not is_general_educational_question(primary_question)
            and not contextual_follow_up
        ):
            return FarmerAIResponse(
                answer=None,
                answer_source="clarification",
                answer_language=language,
                safety_notice=(
                    "Please provide a more specific question. AGROVANTA "
                    "currently generates general explanations only for "
                    "clearly educational questions when suitable "
                    "agricultural evidence is unavailable."
                ),
                follow_up_questions=[
                    "Which crop are you asking about?",
                    "What agricultural concept would you like explained?",
                ],
            )

        evidence: list[dict[str, str]] = []

        if use_historical_evidence:
            evidence = [
                {
                    "original_question": candidate["query"],
                    "historical_answer": candidate["answer"],
                    "source_year": str(
                        candidate.get("source_year")
                        or candidate.get("year")
                        or "Not specified"
                    ),
                    "state": str(
                        candidate.get("source_state")
                        or "Not specified"
                    ),
                    "crop": str(
                        candidate.get("source_crop")
                        or candidate.get("crop")
                        or "Not specified"
                    ),
                }
                for candidate in safe_candidates[:3]
            ]

        user_input = (
            "CURRENT FARMER MESSAGE:\n"
            f"{question.strip()}\n\n"
            "ORIGINAL QUESTION FOR THIS CHAT:\n"
            f"{primary_question}\n\n"
            "AGRICULTURAL CONTEXT:\n"
            f"Crop: {crop or 'Not supplied'}\n"
            f"State: {state or 'Not supplied'}\n"
            f"District: {district or 'Not supplied'}\n"
            f"Season: {season or 'Not supplied'}\n\n"
            "HISTORICAL EVIDENCE:\n"
            f"{evidence if evidence else 'No retrieved evidence.'}\n\n"
            "RESPONSE REQUIREMENTS:\n"
            "- Answer only within the permitted educational scope.\n"
            "- Conversation history may explain the farmer's context, but is not a source.\n"
            "- Do not give treatment, chemical, dosage, or farm-specific "
            "intervention instructions.\n"
            "- If historical evidence is supplied, identify it as "
            "historical and unverified.\n"
            "- If the evidence does not answer the question, say so.\n"
            "- Do not invent sources or citations."
        )

        try:
            generation_args = {
                "instructions": build_farmer_instructions(language),
                "user_input": user_input,
                "max_output_tokens": 1800,
                "conversation_history": history[-12:],
            }
            stream_generator = getattr(self.client, "generate_text_stream", None)
            if on_token is not None and callable(stream_generator):
                chunks: list[str] = []
                async for chunk in stream_generator(**generation_args):
                    chunks.append(chunk)
                    await on_token(chunk)
                generated_answer = "".join(chunks).strip()
            else:
                generated_answer = await self.client.generate_text(**generation_args)
        except IncompleteAIResponseError:
            logger.warning("AGROVANTA withheld an output-token-limited response")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The answer exceeded the response limit and was withheld. Try asking about one part at a time.",
            )
        except SafetyBlockedAIResponseError:
            logger.info("AGROVANTA response was blocked by provider safety filters")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service blocked this answer for safety reasons, so no generated text was shown.",
            )
        except ContentFilteredAIResponseError:
            logger.info("AGROVANTA response was blocked by a content filter")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service could not return this answer because a content filter blocked it.",
            )
        except EmptyAIResponseError:
            logger.warning("AGROVANTA response service returned an empty answer")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service returned an empty answer. Please try again or rephrase the question.",
            )
        except AIQuotaError:
            logger.warning("AGROVANTA response service quota is unavailable")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service is temporarily at capacity. Please try again shortly.",
            )
        except AIAuthenticationError:
            logger.error("AGROVANTA response service rejected its configuration")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service is not configured correctly. Please contact the administrator.",
            )
        except AITimeoutError:
            logger.warning("AGROVANTA response service timed out or was unreachable")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service took too long to respond. Please try again.",
            )
        except Exception:
            logger.exception("AGROVANTA text generation failed")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service is temporarily unavailable. No generated answer could be provided.",
            )

        return FarmerAIResponse(
            answer=generated_answer,
            answer_source=(
                "kcc_historical"
                if use_historical_evidence
                else "ai_general"
            ),
            answer_language=language,
            historical_references=references,
            safety_notice=(
                "This explanation uses historical, unverified KCC records. "
                "It is not verified current agricultural advice."
                if use_historical_evidence
                else
                "General educational information only. This response "
                "is not a verified local agricultural recommendation."
            ),
        )
