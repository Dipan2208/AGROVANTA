from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

AnswerSource = Literal["kcc_historical", "ai_general", "clarification", "abstained"]
ContextField = Literal["crop", "state", "district", "season"]


class AISource(BaseModel):
    title: str
    source_type: str
    url: str | None = None
    publication_date: str | None = None


class HistoricalKCCReference(BaseModel):
    record_id: str
    original_question: str
    answer_available: bool = False
    historical: bool = True
    verified: bool = False


class NLPAnalysisMetadata(BaseModel):
    detected_language: str = "en"
    code_switched: bool = False
    intent: str = "general"
    topic: str = "general_agriculture"
    detected_crops: list[str] = Field(default_factory=list)
    detected_seasons: list[str] = Field(default_factory=list)
    is_follow_up: bool = False


class FarmerAIResponse(BaseModel):
    answer: str | None = None
    answer_source: AnswerSource
    answer_language: str = "en"
    sources: list[AISource] = Field(default_factory=list)
    historical_references: list[HistoricalKCCReference] = Field(default_factory=list)
    safety_notice: str | None = None
    follow_up_questions: list[str] = Field(default_factory=list)
    next_context_field: ContextField | None = None
    nlp_metadata: NLPAnalysisMetadata | None = None
