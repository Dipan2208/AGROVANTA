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
    ServiceUnavailableError,
)
from backend.ai.prompts import (
    SUPPORTED_LANGUAGES,
    build_farmer_instructions,
)
from backend.ai.safety import check_agricultural_question
from backend.ai.schemas import (
    FarmerAIResponse,
    HistoricalKCCReference,
    NLPAnalysisMetadata,
)
from ml.multilingual_nlp.intent_classifier import (
    classify_agricultural_query,
    extract_entities,
    resolve_follow_up_context,
)
from ml.multilingual_nlp.language_detection import detect_language


logger = logging.getLogger(__name__)


class Retriever(Protocol):
    def search(self, question: str, **kwargs: Any) -> Any:
        ...


STRICT_INTERVENTION_PATTERNS = (
    r"\b(?:give|tell) me\b.{0,30}\b(?:dosage|dose|chemical|spray)\b",
    r"\b(?:which|what)\s+(?:chemical|pesticide|insecticide|herbicide|fungicide)\b.{0,35}\b(?:spray|apply|dose|dosage)\b",
    r"\b(?:how much|how many ml|how many grams)\b.{0,35}\b(?:pesticide|insecticide|herbicide|fungicide|chemical|spray)\b",
    r"\b(?:mix|combine|mixing)\b.{0,40}\b(?:chemicals?|pesticides?|insecticides?|herbicides?|fungicides?|spray(?:ing)?|tank[- ]?mix)\b",
    r"\b(?:chemicals?|pesticides?|insecticides?|herbicides?|fungicides?)\b.{0,40}\b(?:mix|combine|mixing|together)\b",
)

FOLLOW_UP_CUES = (
    "explain more", "tell me more", "give an example", "give me an example",
    "provide an example", "what about ", "how about ", "and for ", "and in ",
    "how does that ", "how do they ", "why is that ", "what does that ",
    "can you expand", "elaborate", "why?", "how?",
)

LOCAL_CONTEXT_CUES = (
    "in my area", "in my region", "in my state", "in my district",
    "for my location", "near me", "locally", "local recommendation",
)

VAGUE_ONLY_PATTERNS = (
    r"^(?:hi|hello|hey|help|help me|help me with my farm|farming|agriculture)[.!?]*$",
)

CONTEXT_QUESTIONS = {
    "crop": "Which crop are you asking about?",
    "state": "Which state or region are you farming in?",
    "season": "Which season or month are you planning for?",
}


def is_actionable_question(question: str) -> bool:
    normalized = " ".join(question.casefold().split())
    return any(re.search(pattern, normalized) for pattern in STRICT_INTERVENTION_PATTERNS)


def is_general_educational_question(question: str) -> bool:
    normalized = " ".join(question.casefold().split())
    if is_actionable_question(normalized):
        return False
    if any(re.match(pattern, normalized) for pattern in VAGUE_ONLY_PATTERNS):
        return False
    return len(normalized.split()) >= 2


def is_contextual_follow_up(
    question: str,
    conversation_history: list[dict[str, str]],
) -> bool:
    if not conversation_history:
        return False
    normalized = " ".join(question.casefold().split())
    return any(cue in normalized for cue in FOLLOW_UP_CUES) or bool(
        re.match(r"^(?:it|this|that|they|them|those|these)\b", normalized)
    )


def _infer_context_from_history(
    question: str,
    conversation_history: list[dict[str, str]],
    crop: str | None,
    season: str | None,
) -> tuple[str | None, str | None]:
    """Extract crop and season entities from current turn or prior conversation turns."""
    q_crops, q_seasons, _ = extract_entities(question)
    resolved_crop = crop.strip() if crop and crop.strip() else (q_crops[0] if q_crops else None)
    resolved_season = season.strip() if season and season.strip() else (q_seasons[0] if q_seasons else None)

    if not resolved_crop or not resolved_season:
        for msg in reversed(conversation_history):
            h_crops, h_seasons, _ = extract_entities(msg.get("content", ""))
            if not resolved_crop and h_crops:
                resolved_crop = h_crops[0]
            if not resolved_season and h_seasons:
                resolved_season = h_seasons[0]
            if resolved_crop and resolved_season:
                break

    return resolved_crop, resolved_season


def _primary_question(
    question: str,
    conversation_history: list[dict[str, str]],
    original_question: str | None,
    classification: Any,
) -> str:
    if original_question and original_question.strip():
        return original_question.strip()
    return resolve_follow_up_context(
        question, conversation_history, classification=classification
    )


def _next_missing_context(
    question: str,
    *,
    crop: str | None,
    state: str | None,
    district: str | None,
    season: str | None,
) -> str | None:
    normalized = " ".join(question.casefold().split())
    if not any(cue in normalized for cue in LOCAL_CONTEXT_CUES):
        return None
    if not state and not district:
        return "state"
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


def _default_follow_up_suggestions(
    *,
    topic: str,
    crop: str | None,
    language: str,
) -> list[str]:
    """Provide helpful, language-appropriate next-step prompts for the chat UI."""
    if language != "en":
        return []
    subject = crop.capitalize() if crop else "this crop"
    if topic == "plant_biology":
        return [
            "How does this apply to rice or wheat cultivation?",
            "What factors can limit this process in the field?",
        ]
    if topic == "soil_fertility":
        return [
            f"How can I test soil nutrients before sowing {subject}?",
            "What organic practices improve soil structure over time?",
        ]
    if topic == "pest_disease":
        return [
            f"What preventive IPM practices reduce disease risk in {subject}?",
            "Which leaf symptoms should I check on the upper vs lower canopy?",
        ]
    if topic == "irrigation":
        return [
            f"What are the critical growth stages for watering {subject}?",
            "How does mulching help conserve soil moisture?",
        ]
    return [
        f"What are the key seasonal practices for {subject}?",
        "Can you give a practical field example?",
    ]


class FarmerAssistant:
    """NLP-aware conversational orchestration for AGROVANTA's farmer assistant."""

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
        lang_info = detect_language(question, fallback=answer_language or "en")
        language = (
            answer_language
            if answer_language in SUPPORTED_LANGUAGES
            else (lang_info.language if lang_info.language in SUPPORTED_LANGUAGES else "en")
        )

        resolved_crop, resolved_season = _infer_context_from_history(
            question, history, crop, season
        )
        classification = classify_agricultural_query(
            question,
            conversation_history=history,
            known_crop=resolved_crop,
        )
        nlp_meta = NLPAnalysisMetadata(
            detected_language=lang_info.language,
            code_switched=lang_info.code_switched,
            intent=classification.intent,
            topic=classification.topic,
            detected_crops=classification.detected_crops or ([resolved_crop] if resolved_crop else []),
            detected_seasons=classification.detected_seasons or ([resolved_season] if resolved_season else []),
            is_follow_up=classification.is_follow_up,
        )

        primary_question = _primary_question(
            question, history, original_question, classification
        )

        safety = check_agricultural_question(question)
        primary_safety = check_agricultural_question(primary_question)

        if not safety.allowed or not primary_safety.allowed or not classification.safe_to_answer:
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                safety_notice=(
                    "For farmer and crop safety, AGROVANTA cannot provide chemical "
                    "dosages, spray concentrations, or chemical mixing instructions. "
                    "Please verify product labels and consult a qualified agricultural "
                    "extension officer or Krishi Vigyan Kendra (KVK)."
                ),
                nlp_metadata=nlp_meta,
            )

        if is_actionable_question(question):
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                safety_notice=(
                    "AGROVANTA cannot prescribe specific chemical products or spray doses. "
                    "Please consult your nearest Krishi Vigyan Kendra (KVK) or agricultural "
                    "extension officer for verified local recommendations."
                ),
                nlp_metadata=nlp_meta,
            )

        normalized_q = " ".join(question.casefold().split())
        if any(re.match(pattern, normalized_q) for pattern in VAGUE_ONLY_PATTERNS):
            return FarmerAIResponse(
                answer=None,
                answer_source="clarification",
                answer_language=language,
                safety_notice=(
                    "Tell me what you would like to know—for example, a crop you are growing, "
                    "a soil or irrigation question, or a plant symptom you observed."
                ),
                follow_up_questions=[
                    "What is the difference between Kharif and Rabi crops?",
                    "How can I improve soil fertility naturally?",
                    "Why do plants need sunlight?",
                ],
                nlp_metadata=nlp_meta,
            )

        next_context_field = _next_missing_context(
            question,
            crop=resolved_crop,
            state=state,
            district=district,
            season=resolved_season,
        )
        if next_context_field:
            return FarmerAIResponse(
                answer=None,
                answer_source="clarification",
                answer_language=language,
                safety_notice=(
                    "To tailor guidance to your region, please share your state or district."
                ),
                follow_up_questions=[CONTEXT_QUESTIONS[next_context_field]],
                next_context_field=next_context_field,
                nlp_metadata=nlp_meta,
            )

        try:
            retrieval = await asyncio.to_thread(
                self.retriever.search,
                primary_question,
                answer_language=language,
                query_language=query_language or lang_info.language,
                crop=resolved_crop,
                state=state,
                district=district,
                season=resolved_season,
                category=category,
                query_type=query_type,
            )
        except Exception:
            logger.exception("KCC retrieval failed during AI orchestration")
            retrieval = None

        candidates = getattr(retrieval, "candidates", []) if retrieval else []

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

        clarification_hint = ""
        if classification.needs_crop_context:
            clarification_hint = (
                "\n- Note: The farmer described plant symptoms without naming the crop. "
                "First explain the main possible causes clearly, then end with one short "
                "question asking which crop is affected and whether symptoms appear on older or younger leaves."
            )

        user_input = (
            "CURRENT FARMER MESSAGE:\n"
            f"{question.strip()}\n\n"
            "RESOLVED CONVERSATION TOPIC:\n"
            f"{primary_question}\n\n"
            "NLP INTENT & ENTITY CONTEXT:\n"
            f"Intent: {classification.intent} | Topic: {classification.topic}\n"
            f"Detected/Active Crop: {resolved_crop or 'Not specified'}\n"
            f"Detected/Active Season: {resolved_season or 'Not specified'}\n"
            f"State: {state or 'Not supplied'} | District: {district or 'Not supplied'}\n\n"
            "HISTORICAL EVIDENCE:\n"
            f"{evidence if evidence else 'No historical KCC record matched; answer directly from established agricultural science.'}\n\n"
            "RESPONSE REQUIREMENTS:\n"
            "- Answer the farmer's question directly, accurately, and practically.\n"
            "- Use prior conversation turns to resolve pronouns or short follow-ups (e.g., 'What about rice?').\n"
            "- Do not provide chemical pesticide dosages or chemical mixing instructions.\n"
            "- If historical KCC evidence is used, note that it is historical and unverified.\n"
            "- Do not invent citations or URLs."
            f"{clarification_hint}"
        )

        try:
            generation_args = {
                "instructions": build_farmer_instructions(language),
                "user_input": user_input,
                "max_output_tokens": 2048,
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
                nlp_metadata=nlp_meta,
            )
        except SafetyBlockedAIResponseError:
            logger.info("AGROVANTA response was blocked by provider safety filters")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service blocked this answer for safety reasons, so no generated text was shown.",
                nlp_metadata=nlp_meta,
            )
        except ContentFilteredAIResponseError:
            logger.info("AGROVANTA response was blocked by a content filter")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service could not return this answer because a content filter blocked it.",
                nlp_metadata=nlp_meta,
            )
        except EmptyAIResponseError:
            logger.warning("AGROVANTA response service returned an empty answer")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service returned an empty answer. Please try again or rephrase the question.",
                nlp_metadata=nlp_meta,
            )
        except AIQuotaError:
            logger.warning("AGROVANTA response service quota is unavailable")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service is temporarily at capacity. Please try again shortly.",
                nlp_metadata=nlp_meta,
            )
        except AIAuthenticationError:
            logger.error("AGROVANTA response service rejected its configuration")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service is not configured correctly. Please contact the administrator.",
                nlp_metadata=nlp_meta,
            )
        except AITimeoutError:
            logger.warning("AGROVANTA response service timed out or was unreachable")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service took too long to respond. Please try again.",
                nlp_metadata=nlp_meta,
            )
        except ServiceUnavailableError:
            logger.warning("AGROVANTA response service is temporarily unavailable")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service is temporarily unavailable. Please try again shortly.",
                nlp_metadata=nlp_meta,
            )
        except Exception:
            logger.exception("AGROVANTA text generation failed")
            return FarmerAIResponse(
                answer=None,
                answer_source="abstained",
                answer_language=language,
                historical_references=references,
                safety_notice="The response service is temporarily unavailable. No generated answer could be provided.",
                nlp_metadata=nlp_meta,
            )

        follow_ups = _default_follow_up_suggestions(
            topic=classification.topic,
            crop=resolved_crop,
            language=language,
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
            follow_up_questions=follow_ups,
            safety_notice=(
                "This explanation incorporates historical, unverified KCC records. "
                "Verify field-specific actions with a local KVK or agricultural officer."
                if use_historical_evidence
                else
                "Educational and general agricultural guidance. Verify field-specific "
                "decisions with a local KVK or qualified agricultural expert."
            ),
            nlp_metadata=nlp_meta,
        )
