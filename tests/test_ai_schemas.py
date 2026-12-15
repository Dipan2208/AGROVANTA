import pytest
from pydantic import ValidationError

from backend.ai.schemas import (
    AISource,
    FarmerAIResponse,
    HistoricalKCCReference,
)


def test_valid_ai_response():
    response = FarmerAIResponse(
        answer="Crop rotation means growing different crops in sequence.",
        answer_source="ai_general",
        answer_language="en",
    )

    assert response.answer_source == "ai_general"
    assert response.answer_language == "en"
    assert response.sources == []
    assert response.historical_references == []


def test_historical_kcc_reference_is_unverified():
    reference = HistoricalKCCReference(
        record_id="KCC-001",
        original_question="How to manage pests in rice?",
    )

    assert reference.historical is True
    assert reference.verified is False
    assert reference.answer_available is False


def test_response_can_include_sources():
    source = AISource(
        title="Agricultural Research Document",
        source_type="official_document",
        url="https://example.org/agriculture",
        publication_date="2026-01-01",
    )

    response = FarmerAIResponse(
        answer="Example answer",
        answer_source="ai_general",
        sources=[source],
    )

    assert len(response.sources) == 1
    assert response.sources[0].title == "Agricultural Research Document"


def test_invalid_answer_source_is_rejected():
    with pytest.raises(ValidationError):
        FarmerAIResponse(
            answer="Test",
            answer_source="unverified_source",
        )


def test_abstained_response():
    response = FarmerAIResponse(
        answer=None,
        answer_source="abstained",
        safety_notice="Reliable information is insufficient.",
    )

    assert response.answer is None
    assert response.answer_source == "abstained"
    assert response.safety_notice is not None


def test_follow_up_questions_default_to_empty():
    response = FarmerAIResponse(
        answer="Please provide your crop name.",
        answer_source="clarification",
    )

    assert response.follow_up_questions == []